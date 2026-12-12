"""Голос студии E (решение Дениса 05.12.2026, «E уверенный»): озвучка jobs/voice/<id>.json с voice_id
m1lash-voice-e-v1. Локально на видеокарте: Qwen3-TTS 1.7B Base ICL по образцу C:/M1lash/private/voice_ref_e.

Точность: на каждую реплику до --takes дублей; каждый сразу проверяется faster-whisper. Берём первый дубль
с ASR >= 0.95 и нормальной длиной (без «зажёванных» и затянутых), иначе лучший; ниже 0.80 = NO-GO.
Выход как у denis_voice_tts.py: <out>/audio/<id>.wav (с rate) + manifest.json.

usage: python -I scripts/studio_voice_tts.py --job jobs/voice/X.json --out DIR [--takes 6]
"""
import argparse, hashlib, json, re, subprocess, sys, unicodedata
for _st in (sys.stdout, sys.stderr):  # консоль Windows cp1251 роняла озвучку на «Söğüt», «Mohács»
    try: _st.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
from difflib import SequenceMatcher
from pathlib import Path

# голоса студии: voice_id -> (speaker, образец). F — второй герой (решение Дениса 09.12), синтетический, design_f.py
VOICES = {"m1lash-voice-e-v1": ("voice_e", Path("C:/M1lash/private/voice_ref_e")),
          "m1lash-voice-f-v1": ("voice_f", Path("C:/M1lash/private/voice_ref_f")),
          "m1lash-voice-g-v1": ("voice_g", Path("C:/M1lash/private/voice_ref_g")),
          # голоса Fish Audio от Дениса, клон по его решению 12.12.2026 (AGENTS §3)
          "m1lash-voice-fn-v1": ("voice_fn", Path("C:/M1lash/private/voice_ref_fish_narr")),
          "m1lash-voice-ff-v1": ("voice_ff", Path("C:/M1lash/private/voice_ref_fish_fem")),
          "m1lash-voice-fd-v1": ("voice_fd", Path("C:/M1lash/private/voice_ref_fish_dictor")),
          "m1lash-voice-fk-v1": ("voice_fk", Path("C:/M1lash/private/voice_ref_fish_kubik")),
          "m1lash-voice-fl-v1": ("voice_fl", Path("C:/M1lash/private/voice_ref_fish_lera"))}
M = Path("C:/M1lash/models")
LANGS = {"ru": "Russian", "en": "English"}
RULES = Path(__file__).resolve().parents[1] / "tools" / "voice" / "pronunciation_rules.json"


def speak_text(text):
    """Правила произношения из аудитов: замены слов перед синтезом (ASR сверяем с исходным текстом)."""
    rep = json.loads(RULES.read_text(encoding="utf-8")).get("replace", {}) if RULES.is_file() else {}
    for k, v in rep.items():
        text = re.sub(r"(?i)(?<![а-яёa-z])" + re.escape(k) + r"(?![а-яёa-z])", v, text)
    return text


def norm(t):
    t = unicodedata.normalize("NFKC", t).lower().replace("ё", "е")
    return " ".join(re.findall(r"[а-яa-z0-9]+", t))


def score(text, got, aliases):
    return max(SequenceMatcher(None, norm(x), norm(got)).ratio() for x in [text, *aliases])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--takes", type=int, default=6)
    a = ap.parse_args()
    job = json.loads(Path(a.job).read_text(encoding="utf-8"))
    VOICE_ID = job.get("voice_id")
    if VOICE_ID not in VOICES or job.get("speaker") != VOICES[VOICE_ID][0]:
        raise SystemExit("NO-GO: job voice_id/speaker must be one of " + str({k: v[0] for k, v in VOICES.items()}))
    SPK, REF = VOICES[VOICE_ID]
    params = json.loads((REF / "params.json").read_text(encoding="utf-8"))
    if params.get("voice_id") != VOICE_ID:
        raise SystemExit("NO-GO: wrong reference in " + str(REF))
    lang = job.get("language", "ru")
    inf = dict(params["inference"]); inf.update(job.get("inference", {}))
    out = Path(a.out); (out / "audio").mkdir(parents=True, exist_ok=True)
    import torch, numpy as np, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    from faster_whisper import WhisperModel
    asr = WhisperModel(str(M / "faster-whisper-small"), device="cpu", compute_type="int8")
    model = Qwen3TTSModel.from_pretrained(str(M / "Qwen3-TTS-12Hz-1.7B-Base"), device_map="cuda",
                                          dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True)
    prompt = model.create_voice_clone_prompt(ref_audio=str(REF / "reference_clean.wav"),
                                             ref_text=(REF / "ref_text.txt").read_text(encoding="utf-8").strip(),
                                             x_vector_only_mode=False)
    rows, bad = [], []
    for i, u in enumerate(job["utterances"]):
        text, aliases = u["text"], u.get("asr_text_aliases", [])
        chars = len(norm(text).replace(" ", ""))
        best = None
        for k in range(a.takes):
            torch.manual_seed(733 + i * 100 + k)
            w, sr = model.generate_voice_clone(text=speak_text(text), language=LANGS[lang], voice_clone_prompt=prompt,
                                               max_new_tokens=int(inf["max_new_tokens"]), temperature=float(inf["temperature"]),
                                               top_p=float(inf["top_p"]), repetition_penalty=float(inf["repetition_penalty"]))
            w = np.asarray(w[0], dtype=np.float32)
            raw = out / "audio" / f"{u['id']}.t{k}.wav"; sf.write(raw, w, sr, subtype="PCM_16")
            segs, _ = asr.transcribe(str(raw), language=lang, beam_size=4, condition_on_previous_text=False)
            got = " ".join(s.text.strip() for s in segs).strip()
            s = score(text, got, aliases)
            dur = len(w) / sr
            cps = chars / max(dur, 0.1)              # символов в секунду: 8–22 нормально для живой речи
            ok_len = 7 <= cps <= 24
            # живость (решение 05.12, аудит §2з): на фразе из 4+ слов разброс высоты < 2 полутонов = монотонно
            import librosa
            f0, v, _ = librosa.pyin(librosa.resample(w, orig_sr=sr, target_sr=16000), fmin=75, fmax=450, sr=16000,
                                    frame_length=1024, hop_length=160)
            f0 = f0[v & ~np.isnan(f0)]
            live = float(np.std(12 * np.log2(f0 / np.median(f0)))) if len(f0) > 20 else 3.0
            if len(norm(text).split()) >= 4 and live < 2.0:
                ok_len = False
            print(u["id"], "take", k, "asr", round(s, 3), "dur", round(dur, 2), "cps", round(cps, 1), "f0std", round(live, 2), got, flush=True)
            key = (s >= 0.95 and ok_len, s, -abs(cps - 14))
            if best is None or key > best[0]:
                best = (key, raw, got, s, dur)
            if s >= 0.95 and ok_len:
                break
        _, raw, got, s, dur = best
        wav = out / "audio" / f"{u['id']}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse," + f"atempo={float(u.get('rate', 1.0))}",
                        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)], check=True)
        for f in (out / "audio").glob(f"{u['id']}.t*.wav"):
            f.unlink()
        if s < 0.80:
            bad.append(u["id"])
        rows.append({"id": u["id"], "text": text, "rate": u.get("rate", 1.0), "speaker": SPK, "voice_id": VOICE_ID,
                     "engine": "qwen3-tts-local", "source_file": f"audio/{u['id']}.wav", "asr_text": got,
                     "asr_similarity": round(s, 4), "asr_pass": s >= 0.80, "duration_raw": round(dur, 2),
                     "sha256": hashlib.sha256(wav.read_bytes()).hexdigest()})
    (out / "manifest.json").write_text(json.dumps({"job_id": job["job_id"], "speaker": SPK, "voice_id": VOICE_ID,
        "engine": "qwen3-tts-local", "model": "Qwen3-TTS-12Hz-1.7B-Base", "reference": str(REF) + " (synthetic)",
        "language": lang, "utterances": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TTS_ASR_PASS" if not bad else "TTS_ASR_FAIL " + ",".join(bad), job["job_id"], flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
