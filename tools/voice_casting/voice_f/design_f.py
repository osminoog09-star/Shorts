"""Studio voice F (second hero, Denis 09.12.2026: «один голос у одного героя, второй у другого»).

Designed by description in Qwen3-TTS 1.7B VoiceDesign (Kira-like brief from 05.12: woman ~25, gentle, friendly,
bright, medium pitch). No real person or library voice is cloned. Then Base ICL self-clones 3 extra lines with
different emotions and glues a ~25 s reference to C:/M1lash/private/voice_ref_f.

usage: python -I design_f.py
"""
import json, re, sys, unicodedata
from difflib import SequenceMatcher
from pathlib import Path

M = Path("C:/M1lash/models")
DST = Path("C:/M1lash/private/voice_ref_f")
BRIEF = ("A young American woman in her mid-twenties. Medium pitch, not high and not low. Friendly, bright and warm, "
         "with a light smile and a hint of dry humor in the voice. Relaxed, natural everyday conversation, like a barista "
         "chatting with a regular customer. Clear General American accent. Not breathy, not childish, not a newsreader.")
BASE_TEXT = ("Hey, good morning! So, the usual? Okay, quick question before I ring you up. "
             "We have a new seasonal syrup, it's kind of a lot, but people love it. No pressure though.")
EXTRA = ["Wait, seriously? You did that yourself? Honestly, that's kind of impressive.",
         "No, no, no, that's not how this works. You have to press the green button first.",
         "Okay, so here's the thing. It takes about two minutes, and then you're all set."]


def norm(t):
    t = unicodedata.normalize("NFKC", t).lower()
    return " ".join(re.findall(r"[a-z0-9]+", t))


def main():
    import torch, numpy as np, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    from faster_whisper import WhisperModel
    DST.mkdir(parents=True, exist_ok=True)
    asr = WhisperModel(str(M / "faster-whisper-small"), device="cpu", compute_type="int8")

    def sc(f, text):
        segs, _ = asr.transcribe(str(f), language="en", beam_size=4)
        return SequenceMatcher(None, norm(text), norm(" ".join(s.text for s in segs))).ratio()

    kw = dict(device_map="cuda", dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True)
    design = Qwen3TTSModel.from_pretrained(str(M / "Qwen3-TTS-12Hz-1.7B-VoiceDesign"), **kw)
    best = None
    for seed in (11, 22, 33, 44):
        torch.manual_seed(seed)
        w, sr = design.generate_voice_design(text=BASE_TEXT, language="English", instruct=BRIEF,
                                             max_new_tokens=700, temperature=0.8)
        f = DST / f"_design_s{seed}.wav"; sf.write(f, w[0], sr)
        s = sc(f, BASE_TEXT); print("design seed", seed, round(s, 3), flush=True)
        if best is None or s > best[0]:
            best = (s, seed, f)
    del design; torch.cuda.empty_cache()
    src = best[2]
    model = Qwen3TTSModel.from_pretrained(str(M / "Qwen3-TTS-12Hz-1.7B-Base"), **kw)
    prompt = model.create_voice_clone_prompt(ref_audio=str(src), ref_text=BASE_TEXT, x_vector_only_mode=False)
    base, sr = sf.read(str(src), dtype="float32")
    parts, texts = [base], [BASE_TEXT]
    for i, text in enumerate(EXTRA):
        b2 = None
        for k in range(4):
            torch.manual_seed(900 + i * 10 + k)
            a, r = model.generate_voice_clone(text=text, language="English", voice_clone_prompt=prompt,
                                              max_new_tokens=400, temperature=0.9, top_p=0.95, repetition_penalty=1.05)
            a = np.asarray(a[0], dtype=np.float32); tmp = DST / f"_x{i}{k}.wav"; sf.write(tmp, a, r)
            s = sc(tmp, text); print("extra", i, k, round(s, 3), flush=True)
            if b2 is None or s > b2[0]:
                b2 = (s, a)
            if s >= 0.97:
                break
        if b2[0] < 0.9:
            raise SystemExit(f"NO-GO extra {i} {b2[0]:.2f}")
        parts.append(b2[1]); texts.append(text)
    gap = np.zeros(int(0.45 * sr), dtype=np.float32)
    out = np.concatenate([x for p in parts for x in (p, gap)])
    out = out / max(1e-6, np.abs(out).max()) * 0.89
    sf.write(DST / "reference_clean.wav", out, sr, subtype="PCM_16")
    (DST / "ref_text.txt").write_text(" ".join(texts), encoding="utf-8")
    (DST / "params.json").write_text(json.dumps({
        "schema_version": 1, "speaker": "voice_f", "voice_id": "m1lash-voice-f-v1", "engine": "qwen3-tts-local",
        "model_id": "Qwen/Qwen3-TTS-12Hz-1.7B-Base", "clone_mode": "icl", "language": "English",
        "origin": f"synthetic: Qwen3-TTS 1.7B VoiceDesign seed {best[1]} (tools/voice_casting/voice_f/design_f.py) "
                  "+ 3 self-cloned lines; no real person cloned", "brief": BRIEF,
        "approved_by": "denis (rule 09.12: second hero gets own designed voice)", "approved_at": "2026-12-10",
        "inference": {"max_new_tokens": 400, "temperature": 0.9, "top_p": 0.95, "repetition_penalty": 1.05},
        "no_fallback": True}, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in DST.glob("_x*.wav"):
        f.unlink()
    print("REF_F_OK", round(len(out) / sr, 1), "s seed", best[1])


if __name__ == "__main__":
    main()
