"""Переозвучить одну реплику голосом студии E, пока аудит (tools/voice/audit.py) не даст PASS (Studio SKILL §2з).

Генерирует до N дублей, каждый проверяет полным аудитом (слова, ударения/аканье, темп, чистота, живость),
берёт первый PASS, иначе лучший (меньше замечаний, живее). Заменяет audio/<id>.wav и строку в manifest.json.

usage: python tools/voice/fix_line.py <voice_out_dir> <job.json> <line_id> [--takes 10]
"""
import hashlib, json, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import audit as A
import studio_voice_tts as T


def main():
    d, job_p, lid = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    takes = int(sys.argv[sys.argv.index("--takes") + 1]) if "--takes" in sys.argv else 10
    job = json.loads(job_p.read_text(encoding="utf-8"))
    u = next(x for x in job["utterances"] if x["id"] == lid)
    lang = job.get("language", "ru")
    params = json.loads((T.REF / "params.json").read_text(encoding="utf-8"))
    inf = dict(params["inference"]); inf.update(job.get("inference", {}))
    rules = json.loads(A.RULES.read_text(encoding="utf-8")) if A.RULES.is_file() else {}
    import torch, numpy as np, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    from faster_whisper import WhisperModel
    asr = WhisperModel(str(A.WHISPER), device="cpu", compute_type="int8")
    model = Qwen3TTSModel.from_pretrained(str(T.M / "Qwen3-TTS-12Hz-1.7B-Base"), device_map="cuda",
                                          dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True)
    prompt = model.create_voice_clone_prompt(ref_audio=str(T.REF / "reference_clean.wav"),
                                             ref_text=(T.REF / "ref_text.txt").read_text(encoding="utf-8").strip(),
                                             x_vector_only_mode=False)
    best = None
    for k in range(takes):
        torch.manual_seed(4100 + k)
        w, sr = model.generate_voice_clone(text=T.speak_text(u["text"]), language=T.LANGS[lang], voice_clone_prompt=prompt,
                                           max_new_tokens=int(inf["max_new_tokens"]), temperature=float(inf["temperature"]),
                                           top_p=float(inf["top_p"]), repetition_penalty=float(inf["repetition_penalty"]))
        raw = d / "audio" / f"{lid}.fix{k}.wav"
        sf.write(raw, np.asarray(w[0], dtype=np.float32), sr, subtype="PCM_16")
        r = A.audit_line(raw, u["text"], u.get("asr_text_aliases", []), asr, lang, rules)
        print("take", k, r["verdict"], r["heard"], "|", "; ".join(r["issues"]) or "ok", flush=True)
        key = ({"PASS": 2, "WARN": 1, "FAIL": 0}[r["verdict"]], -len(r["issues"]), r["f0_std_st"] or 0)
        if best is None or key > best[0]:
            best = (key, raw, r)
        if r["verdict"] == "PASS":
            break
    _, raw, r = best
    wav = d / "audio" / f"{lid}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse," + f"atempo={float(u.get('rate', 1.0))}",
                    "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)], check=True)
    for f in (d / "audio").glob(f"{lid}.fix*.wav"):
        f.unlink()
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    for x in man["utterances"]:
        if x["id"] == lid:
            x.update({"asr_text": r["heard"], "asr_similarity": r["asr_similarity"], "audit": r["verdict"],
                      "sha256": hashlib.sha256(wav.read_bytes()).hexdigest()})
    (d / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    print("FIX", lid, r["verdict"])
    return 0 if r["verdict"] != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main())
