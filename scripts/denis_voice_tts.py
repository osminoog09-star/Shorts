#!/usr/bin/env python3
"""Offline Qwen3-TTS 1.7B Base ICL for the owner's private Denis voice.

No TTS provider fallback. References NEVER leave runner.temp. Output is WAV +
manifest, with a separate faster-whisper ASR check and owner hearing pending.
"""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import gc
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unicodedata

NAME = re.compile(r"[a-z][a-z0-9_]{1,48}\Z")
JOB_NAME = re.compile(r"[a-z][a-z0-9_]{2,48}\Z")
EXPECTED_VOICE = "denis-qwen3tts-reference-v1"


class VoiceError(RuntimeError):
    pass



def _thermal_guard(tag: str) -> None:
    """Denis's PC only: pause while the RTX is >= 75 C (scripts/pc/thermal.py). No-op in CI/without nvidia-smi."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent / "pc"))
        from thermal import guard
        guard(tag)
    except Exception:
        pass

def job_config(job_path: Path) -> tuple[str, list[dict]]:
    if not job_path.as_posix().endswith(".json"):
        raise VoiceError("NO-GO: ожидается jobs/voice/<id>.json")
    try:
        obj = json.loads(job_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise VoiceError("NO-GO: jobs/voice JSON отсутствует/испорчен") from exc
    job_id = obj.get("job_id")
    if not isinstance(job_id, str) or not JOB_NAME.fullmatch(job_id):
        raise VoiceError("NO-GO: некорректный ID голосового задания")
    if obj.get("voice_id") != EXPECTED_VOICE or obj.get("speaker") != "denis":
        raise VoiceError("NO-GO: только подтверждённый голос Дениса, другой запрещён")
    lines = obj.get("utterances")
    if not isinstance(lines, list) or not 1 <= len(lines) <= 8:
        raise VoiceError("NO-GO: от одной до восьми коротких реплик за workflow")
    ids = set()
    for u in lines:
        if not isinstance(u, dict):
            raise VoiceError("NO-GO: каждая реплика должна быть объектом")
        name, phrase, rate = u.get("id"), u.get("text"), u.get("rate")
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in ids:
            raise VoiceError("NO-GO: повторяющийся или некорректный id реплики")
        ids.add(name)
        if not isinstance(phrase, str) or not 5 <= len(phrase.strip()) <= 220:
            raise VoiceError("NO-GO: текст реплики должен содержать от 5 до 220 символов")
        if not isinstance(rate, (float, int)) or isinstance(rate, bool) or not 0.85 <= rate <= 1.15:
            raise VoiceError("NO-GO: rate от 0.85 до 1.15, не меняй голос через сильный time-stretch")
        aliases = u.get("asr_text_aliases", [])
        if (not isinstance(aliases, list) or len(aliases) > 3 or
                any(not isinstance(x, str) or not 5 <= len(x.strip()) <= 220 for x in aliases)):
            raise VoiceError("NO-GO: asr_text_aliases must be at most three explicit transcript spellings")
    return job_id, lines


def cpu_dtype_name(cpuinfo: str = "/proc/cpuinfo") -> str:
    """bfloat16 without AVX512-BF16/AMX is emulated and 20-30x slower (run 49019974682: 89 min for 299 chars)."""
    try:
        flags = Path(cpuinfo).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return "bfloat16"
    return "bfloat16" if "avx512_bf16" in flags or "amx_bf16" in flags else "float32"


TAKES_BUDGET_S = 50 * 60  # extra takes stop here, the base take of every line is always made


def job_takes(job_path: Path) -> int:
    """Optional "takes": 1..5 — several seeds per line; the liveliest take that passes ASR and tempo is kept."""
    takes = json.loads(job_path.read_text(encoding="utf-8")).get("takes", 1)
    if isinstance(takes, bool) or not isinstance(takes, int) or not 1 <= takes <= 5:
        raise VoiceError("NO-GO: takes от 1 до 5")
    return takes


def pick_take(rows: list[dict]) -> dict:
    """ASR >= 0.93 and natural tempo first, then the widest pitch movement (capped: over 5 st is a glitch, not acting)."""
    def key(r):
        good = r["asr"] >= 0.93 and 7 <= r["cps"] <= 24 and r["f0_std"] <= 5.0
        return (good, r["f0_std"] if good else r["asr"])
    return max(rows, key=key)


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().replace("ё", "е")
    return " ".join(re.findall(r"[а-яa-z0-9]+", text))


def asr_match(expected: str, recognized: str, aliases=()) -> tuple[float, str]:
    """Match explicitly reviewed alternate spellings, e.g. a localized film name.

    This changes ASR spelling comparison only, never generated text or voice.
    No implicit transliteration and no lowering of the 0.80 threshold.
    """
    # Russian character transcripts have a small alphabet. At >=200 chars the
    # default autojunk heuristic discards common letters and can score a 96%
    # match as 37% after one initial spelling difference. Compare all characters;
    # keep the same 0.80 acceptance threshold and explicit aliases.
    return max(((SequenceMatcher(None, norm(candidate), norm(recognized), autojunk=False).ratio(), candidate)
                for candidate in [expected, *aliases]), key=lambda x: x[0])


def check_inputs(assets: Path, job: Path, model_dir: Path) -> tuple[str, list[dict], dict]:
    job_id, lines = job_config(job)
    for filename in ("reference_clean.wav", "ref_text.txt", "params.json"):
        if not (assets / filename).is_file():
            raise VoiceError("BLOCKED: нет проверенного private " + filename)
    try:
        ref_text = (assets / "ref_text.txt").read_text(encoding="utf-8").strip()
        params = json.loads((assets / "params.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise VoiceError("NO-GO: private reference text/params не читаются") from exc
    if (not ref_text or len(ref_text) < 20
            or params.get("voice_id") != EXPECTED_VOICE
            or params.get("model_id") != "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
            or params.get("no_fallback") is not True
            or params.get("clone_mode") != "icl"):
        raise VoiceError("NO-GO: private Denis ICL parameters invalid; no fallback")
    if not model_dir.is_dir() or not (model_dir / "config.json").is_file():
        raise VoiceError("BLOCKED: Qwen3-TTS 1.7B Base model weights not downloaded")
    return job_id, lines, params


def encode_rate(src: Path, dst: Path, rate: float) -> None:
    if abs(rate - 1.0) < 0.0001:
        src.replace(dst)
        return
    cmd = ["ffmpeg", "-v", "error", "-xerror", "-y", "-i", str(src),
           "-af", "atempo=" + format(rate, ".4f"), "-ac", "1", "-ar", "24000",
           "-c:a", "pcm_s16le", str(dst)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if p.returncode:
        raise VoiceError("NO-GO: не удалось применить rate без изменения тембра")
    src.unlink(missing_ok=True)


PROFILE = Path(__file__).resolve().parents[1] / "tools" / "voice" / "inference_profile.json"
TUNABLE = {"temperature": (0.3, 1.2), "top_p": (0.5, 1.0), "repetition_penalty": (1.0, 1.3)}


def inference_args(params: dict, job: Path) -> dict:
    """Private params.json (SHA-pinned) → repo profile (owner-approved) → per-job "inference" override."""
    args = dict(params.get("inference", {}))
    layers = []
    if PROFILE.is_file():
        layers.append(json.loads(PROFILE.read_text(encoding="utf-8")).get("inference", {}))
    layers.append(json.loads(job.read_text(encoding="utf-8")).get("inference", {}))
    for layer in layers:
        for k, v in layer.items():
            lo_hi = TUNABLE.get(k)
            if lo_hi is None or isinstance(v, bool) or not isinstance(v, (int, float)) or not lo_hi[0] <= v <= lo_hi[1]:
                raise VoiceError(f"NO-GO: inference override {k}={v!r} not allowed")
            args[k] = float(v)
    return args


LANGS = {"ru": "Russian", "en": "English"}  # job "language" (05.12.2026: English channel M1lash93eng)


def generate(job: Path, assets: Path, model_dir: Path, output: Path) -> dict:
    job_id, lines, params = check_inputs(assets, job, model_dir)
    lang = json.loads(job.read_text(encoding="utf-8")).get("language", "ru")
    if lang not in LANGS:
        raise VoiceError("NO-GO: unsupported job language " + lang)
    for k, v in {"ORT_DISABLE_TELEMETRY": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
                 "TRANSFORMERS_OFFLINE": "1", "DO_NOT_TRACK": "1",
                 "GRADIO_ANALYTICS_ENABLED": "False", "TOKENIZERS_PARALLELISM": "false"}.items():
        os.environ[k] = v
    import torch
    import numpy as np
    import soundfile as sf
    from qwen_tts import Qwen3TTSModel

    device = os.environ.get("M1LASH_TTS_DEVICE", "cpu")  # ПК Дениса: cuda (scripts/pc/local_jobs.py), CI: cpu
    if device == "cpu":
        torch.set_num_threads(max(2, min(4, os.cpu_count() or 2)))
        torch.set_num_interop_threads(1)
    started = time.monotonic()
    dtype = torch.bfloat16 if device != "cpu" else getattr(torch, cpu_dtype_name())
    print("DEVICE", device, "dtype", dtype, "threads", torch.get_num_threads(), flush=True)
    try:
        model = Qwen3TTSModel.from_pretrained(
            str(model_dir), device_map=device, dtype=dtype,
            attn_implementation="eager", local_files_only=True
        )
    except Exception as exc:
        raise VoiceError("BLOCKED: Qwen3-TTS 1.7B Base failed to load; check CPU RAM/weights/torch") from exc
    ref_text = (assets / "ref_text.txt").read_text(encoding="utf-8").strip()
    try:
        prompt = model.create_voice_clone_prompt(
            ref_audio=str(assets / "reference_clean.wav"),
            ref_text=ref_text, x_vector_only_mode=False
        )
    except Exception as exc:
        raise VoiceError("BLOCKED: Qwen3-TTS ICL failed to encode private Denis reference") from exc
    print("QWEN_MODEL_READY seconds=", round(time.monotonic() - started, 1), flush=True)
    out_audio = output / "audio"
    out_audio.mkdir(parents=True, exist_ok=True)
    utterances = []
    args = inference_args(params, job)
    print("INFERENCE temperature=", args.get("temperature"), "top_p=", args.get("top_p"), flush=True)
    takes = job_takes(job)
    for i, u in enumerate(lines):
        _thermal_guard(u["id"])
        print("SYNTHESIZE", u["id"], "length_chars", len(u["text"]), flush=True)
        torch.manual_seed(733 + i)
        try:
            audio, sample_rate = model.generate_voice_clone(
                text=u["text"], language=LANGS[lang], voice_clone_prompt=prompt,
                max_new_tokens=int(args.get("max_new_tokens", 400)),
                temperature=float(args.get("temperature", 0.55)),
                top_p=float(args.get("top_p", 0.85)),
                repetition_penalty=float(args.get("repetition_penalty", 1.05))
            )
            arr = np.asarray(audio[0], dtype=np.float32)
        except Exception as exc:
            raise VoiceError("NO-GO: Qwen3-TTS failed to generate id=" + u["id"]) from exc
        if arr.ndim != 1 or not np.isfinite(arr).all() or len(arr) < sample_rate // 2:
            raise VoiceError("NO-GO: Qwen3-TTS returned empty/nonfinite audio " + u["id"])
        temp = out_audio / (u["id"] + ".unrate.wav")
        wav = out_audio / (u["id"] + ".wav")
        sf.write(str(temp), arr, sample_rate, subtype="PCM_16")
        encode_rate(temp, wav, float(u["rate"]))
        if not wav.is_file() or wav.stat().st_size < 16000:
            raise VoiceError("NO-GO: WAV output incomplete " + u["id"])
        utterances.append({
            "id": u["id"], "text": u["text"], "rate": u["rate"],
            "speaker": "denis", "voice_id": EXPECTED_VOICE, "engine": "qwen3-tts-local",
            "source_file": "audio/" + u["id"] + ".wav",
            "sha256": hashlib.sha256(wav.read_bytes()).hexdigest(),
            "sample_rate": 24000, "asr_text": None, "asr_similarity": None,
            "owner_hearing": "pending",
            "asr_text_aliases": u.get("asr_text_aliases", []),
        })
        print("WAV_GENERATED", u["id"], wav.stat().st_size, "bytes", flush=True)
    for k in range(1, takes):
        # extra takes: same text and reference, other seeds; take 0 above keeps the historical seed
        for i, u in enumerate(lines):
            if time.monotonic() - started > TAKES_BUDGET_S:
                print("TAKES_BUDGET reached at take", k, u["id"], flush=True)
                break
            _thermal_guard(u["id"])
            torch.manual_seed(733 + i + 100 * k)
            audio, sample_rate = model.generate_voice_clone(
                text=u["text"], language=LANGS[lang], voice_clone_prompt=prompt,
                max_new_tokens=min(int(args.get("max_new_tokens", 400)), 40 + int(2.2 * len(u["text"]))),
                temperature=float(args.get("temperature", 0.55)), top_p=float(args.get("top_p", 0.85)),
                repetition_penalty=float(args.get("repetition_penalty", 1.05)))
            arr = np.asarray(audio[0], dtype=np.float32)
            if arr.ndim == 1 and np.isfinite(arr).all() and len(arr) >= sample_rate // 2:
                raw = out_audio / f"{u['id']}.unrate.wav"
                sf.write(str(raw), arr, sample_rate, subtype="PCM_16")
                encode_rate(raw, out_audio / f"{u['id']}.take{k}.wav", float(u["rate"]))
                print("TAKE", u["id"], k, round(len(arr) / sample_rate, 2), "s at", round(time.monotonic() - started), flush=True)
    del model, prompt
    gc.collect()
    # Do not load Whisper while 1.7B Qwen weights occupy runner RAM.
    try:
        from faster_whisper import WhisperModel
        # GitHub Actions pre-downloads the PUBLIC CTranslate2 model before Qwen
        # inference. Loading that exact local snapshot avoids network/timeouts
        # after a lengthy CPU synthesis run. This is ASR verification, NOT a
        # voice engine fallback or a private sample download.
        whisper_local = os.environ.get("WHISPER_LOCAL_PATH", "").strip()
        if whisper_local:
            if not (Path(whisper_local) / "model.bin").is_file():
                raise VoiceError("BLOCKED: cached faster-whisper model.bin is missing")
            whisper = WhisperModel(whisper_local, device="cuda" if os.environ.get("M1LASH_TTS_DEVICE") == "cuda" else "cpu",
                                   compute_type="float16" if os.environ.get("M1LASH_TTS_DEVICE") == "cuda" else "int8",
                                   cpu_threads=2, num_workers=1, local_files_only=True)
        else:
            whisper = WhisperModel("small", device="cpu", compute_type="int8",
                                   cpu_threads=2, num_workers=1, download_root=os.path.join(
                                       os.environ.get("HF_HOME", "/tmp"), "whisper"))
    except VoiceError:
        raise
    except Exception as exc:
        raise VoiceError("BLOCKED: faster-whisper small model unavailable (" +
                         type(exc).__name__ + "); pre-download the PUBLIC CTranslate2 snapshot") from exc
    if takes > 1:
        import librosa
        for item in utterances:
            wav = output / item["source_file"]
            rows = []
            for cand in [wav, *sorted(out_audio.glob(item["id"] + ".take*.wav"))]:
                y, _ = librosa.load(str(cand), sr=16000, mono=True)
                segs, _ = whisper.transcribe(y, language=lang, beam_size=4, vad_filter=False,
                                             condition_on_previous_text=False)
                got = " ".join(s.text.strip() for s in segs)
                f0, voiced, _ = librosa.pyin(y, fmin=60, fmax=400, sr=16000, frame_length=1024, hop_length=160)
                f0 = f0[voiced & ~np.isnan(f0)]
                rows.append({"file": cand, "asr": round(asr_match(item["text"], got, item["asr_text_aliases"])[0], 4),
                             "cps": round(len(norm(item["text"]).replace(" ", "")) / max(len(y) / 16000, 0.1), 1),
                             "f0_std": round(float(np.std(12 * np.log2(f0 / np.median(f0)))), 2) if len(f0) > 20 else 0.0})
            best = pick_take(rows)
            item["takes"] = [{**x, "file": x["file"].name, "chosen": x is best} for x in rows]
            print("TAKES", item["id"], json.dumps(item["takes"]), flush=True)
            if best["file"] != wav:
                best["file"].replace(wav)
            for cand in out_audio.glob(item["id"] + ".take*.wav"):
                cand.unlink()
            item["sha256"] = hashlib.sha256(wav.read_bytes()).hexdigest()
    for item in utterances:
        wav = output / item["source_file"]
        p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1",
                            "-ar", "16000", "-f", "f32le", "-"], capture_output=True)
        if p.returncode:
            raise VoiceError("NO-GO: unable to decode WAV for ASR")
        data = np.frombuffer(p.stdout, dtype=np.float32)
        try:
            segs, _ = whisper.transcribe(data, language=lang, beam_size=4,
                                         vad_filter=False, condition_on_previous_text=False, word_timestamps=True)
            segs = list(segs)
            recognized = " ".join(s.text.strip() for s in segs).strip()
            item["duration"] = round(len(data) / 16000, 3)
            item["words"] = [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for s in segs for w in (s.words or [])]
        except Exception as exc:
            raise VoiceError("NO-GO: ASR inference failed: " + item["id"]) from exc
        score, matched = asr_match(item["text"], recognized, item.get("asr_text_aliases", []))
        expected = norm(matched)
        got = norm(recognized)
        item["asr_matched_spelling"] = matched
        item["asr_text"] = recognized
        item["asr_similarity"] = round(score, 4)
        print("ASR", item["id"], "similarity=", round(score, 4), flush=True)
        passed = not (score < 0.80 or len(got) < max(5, int(len(expected) * 0.55)))
        item["asr_pass"] = passed
        if not passed:
            report = {"job_id": job_id, "failed_id": item["id"], "expected": item["text"],
                      "asr_text": recognized, "similarity": score}
            (output / "asr_failure.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            # soft mode (long projects, 07.11.2026): keep the other lines; the failed line is marked asr_pass=false and must be
            # re-synthesized by the caller — it is never used as is. Threshold 0.80 unchanged.
            if os.environ.get("M1LASH_ASR_SOFT") != "1":
                raise VoiceError("NO-GO: ASR does not match Denis speech id=" + item["id"])
    manifest = {
        "job_id": job_id, "speaker": "denis", "voice_id": EXPECTED_VOICE,
        "engine": "qwen3-tts-local", "model": "Qwen3-TTS-12Hz-1.7B-Base",
        "reference": "owner-private Drive SHA256-verified; not included in artifact",
        "utterances": utterances, "owner_hearing": "pending", "publication": "forbidden",
        "generation_seconds": round(time.monotonic() - started, 1)
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failed = [u["id"] for u in utterances if u.get("asr_pass") is False]
    print("TTS_ASR_PARTIAL" if failed else "TTS_ASR_PASS", job_id, len(utterances) - len(failed), "failed=" + ",".join(failed), "owner_hearing=pending", flush=True)
    return manifest


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--job", type=Path, required=True)
    p.add_argument("--assets", type=Path, required=True)
    p.add_argument("--model-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        generate(args.job, args.assets, args.model_dir, args.output)
    except VoiceError as exc:
        print("::error::" + str(exc), file=sys.stderr)
        return 1
    except Exception as exc:
        print("::error::NO-GO: unexpected local Qwen/ASR runtime failure " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
