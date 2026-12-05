"""Голос студии E (Денис 05.12.2026 выбрал «E уверенный»): собрать длинный образец для ICL.

Исходник: VoiceDesign-образец E (seed 33, cast.py). Модель Base клонирует его на трёх фразах разной эмоции
(удивление и вопрос, раздражение, спокойное объяснение), берём дубль с лучшим ASR, склеиваем с исходником.
Итог ~30 с: тот же тембр, но шире интонации и больше звуков русского языка, клон стабильнее.
Пишет C:/M1lash/private/voice_ref_e/{reference_clean.wav, ref_text.txt, params.json}. Синтетический голос,
никого не клонируем.

usage: python -I build_ref.py SRC_REF_WAV
"""
import json, re, sys, unicodedata
from difflib import SequenceMatcher
from pathlib import Path

M = Path("C:/M1lash/models")
DST = Path("C:/M1lash/private/voice_ref_e")
BASE_TEXT = ("Слушай, я тебе сейчас такое расскажу! Вчера купил умный чайник. Умный, да? "
             "А он мне в три часа ночи пишет: хозяин, вода закончилась. Ну спасибо, дружище, очень вовремя.")
EXTRA = [
    "Подожди, в смысле? Ты серьёзно? Я же только вчера всё проверил, всё работало!",
    "Нет, ну это уже перебор. Третий раз за неделю! Кто вообще это придумал?",
    "На самом деле всё просто. Кнопка включается ключом, а мы просто жмём её по привычке и ждём.",
]


def norm(t):
    t = unicodedata.normalize("NFKC", t).lower().replace("ё", "е")
    return " ".join(re.findall(r"[а-яa-z0-9]+", t))


def main():
    src = Path(sys.argv[1])
    import torch, numpy as np, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    from faster_whisper import WhisperModel
    asr = WhisperModel(str(M / "faster-whisper-small"), device="cpu", compute_type="int8")
    model = Qwen3TTSModel.from_pretrained(str(M / "Qwen3-TTS-12Hz-1.7B-Base"), device_map="cuda",
                                          dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True)
    prompt = model.create_voice_clone_prompt(ref_audio=str(src), ref_text=BASE_TEXT, x_vector_only_mode=False)
    base, sr = sf.read(str(src), dtype="float32")
    parts, texts = [base], [BASE_TEXT]
    DST.mkdir(parents=True, exist_ok=True)
    for i, text in enumerate(EXTRA):
        best = None
        for k in range(4):
            torch.manual_seed(900 + i * 10 + k)
            a, r = model.generate_voice_clone(text=text, language="Russian", voice_clone_prompt=prompt,
                                              max_new_tokens=400, temperature=0.9, top_p=0.95, repetition_penalty=1.05)
            a = np.asarray(a[0], dtype=np.float32)
            tmp = DST / f"_take{i}{k}.wav"; sf.write(tmp, a, r)
            segs, _ = asr.transcribe(str(tmp), language="ru", beam_size=4)
            s = SequenceMatcher(None, norm(text), norm(" ".join(x.text for x in segs))).ratio()
            print("extra", i, "take", k, round(s, 3), flush=True)
            if best is None or s > best[0]:
                best = (s, a)
            tmp.unlink()
            if s >= 0.97:
                break
        if best[0] < 0.9:
            raise SystemExit(f"NO-GO: extra {i} ASR {best[0]:.2f}")
        parts.append(best[1]); texts.append(text)
    gap = np.zeros(int(0.45 * sr), dtype=np.float32)
    out = np.concatenate([x for p in parts for x in (p, gap)])
    out = out / max(1e-6, np.abs(out).max()) * 0.89
    sf.write(DST / "reference_clean.wav", out, sr, subtype="PCM_16")
    (DST / "ref_text.txt").write_text(" ".join(texts), encoding="utf-8")
    (DST / "params.json").write_text(json.dumps({
        "schema_version": 1, "speaker": "voice_e", "voice_id": "m1lash-voice-e-v1", "engine": "qwen3-tts-local",
        "model_id": "Qwen/Qwen3-TTS-12Hz-1.7B-Base", "clone_mode": "icl", "language": "Russian",
        "origin": "synthetic: Qwen3-TTS 1.7B VoiceDesign (tools/voice_casting/narrator_2026_12/cast.py E_uveren seed 33) "
                  "+ 3 self-cloned emotional lines; no real person cloned",
        "approved_by": "denis", "approved_at": "2026-12-05",
        "inference": {"max_new_tokens": 400, "temperature": 0.9, "top_p": 0.95, "repetition_penalty": 1.05},
        "no_fallback": True}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("REF_OK", round(len(out) / sr, 1), "s")


if __name__ == "__main__":
    main()
