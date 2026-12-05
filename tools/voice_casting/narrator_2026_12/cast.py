"""Кастинг нового голоса M1lash (Денис 05.12.2026: «сам придумай голос, который будет людям приятно слушать»).

Шаг 1: Qwen3-TTS 1.7B VoiceDesign рисует голос по описанию на живом образце (несколько сидов, лучший по ASR).
Шаг 2: Qwen3-TTS 1.7B Base клонирует этот синтетический образец (ICL) и говорит реплики лабы, чтобы голос был
одинаковым во всех фразах. Никаких реальных людей не клонируем. Локально, бесплатно.

usage: python cast.py OUT_DIR [cand ...]
"""
import json, os, re, sys, unicodedata
from difflib import SequenceMatcher
from pathlib import Path

M = Path("C:/M1lash/models")
REF_TEXT = ("Слушай, я тебе сейчас такое расскажу! Вчера купил умный чайник. Умный, да? "
            "А он мне в три часа ночи пишет: хозяин, вода закончилась. Ну спасибо, дружище, очень вовремя.")
LINES = [
    ("lift1", "Ну! Закрывайся уже!"), ("lift2", "В смысле? Я её годами жму!"),
    ("lift3", "А зачем она тогда?"), ("lift4", "Всё равно буду жать."),
    ("shagi1", "Ещё десять шагов, и я спортсмен!"), ("shagi2", "В смысле? Как ты понял?!"),
    ("shagi3", "Ладно. Барсик, работай!"), ("shagi4", "Хозяин тут я!"),
]
CANDS = {
    "A_teplyi": "A Russian man around 30 with a warm, friendly, medium-low baritone voice. Smiling, relaxed and "
                "charismatic, like a likeable storyteller telling a funny story to a friend. Lively natural intonation "
                "with clear rises and falls, crisp diction, native Russian pronunciation and stress. Not a newsreader, not robotic.",
    "B_energ": "A Russian guy around 25 with a bright, clear, medium-pitched voice. Energetic, playful and expressive, "
               "like a popular comedy YouTuber: quick reactions, real surprise and irony in the voice, wide intonation range. "
               "Native Russian pronunciation and stress, clean consonants. Not shouting, not childish.",
    "C_barhat": "A Russian man around 35 with a deep, velvety, resonant low voice. Calm and confident with a dry, ironic "
                "sense of humour, pleasant to listen to for a long time, like a premium podcast host. Expressive but "
                "unhurried, native Russian pronunciation and stress, clear articulation.",
    "E_uveren": "A young Russian man around 27 with a clear, confident, medium-low voice and smooth, measured, conversational "
                "delivery. Calm and self-assured, slightly serious but friendly, expressive storytelling with clean "
                "articulation, like a popular explainer channel narrator. Native Russian pronunciation and stress.",
    # второй голос (Денис 05.12: «что-то похожее на Киру с Fish Audio»: женщина ~25, мягкая, дружелюбная, светлая, разговорная)
    "F1_myagkaya": "A young Russian woman in her mid-twenties with a gentle, friendly, bright voice. Soft and warm, relaxed "
                   "conversational delivery with a light smile, like chatting with a close friend over tea. Clear native Russian "
                   "pronunciation and stress, natural intonation. Not breathy, not childish, not a newsreader.",
    "F2_svetlaya": "A Russian woman about 25 with a bright, clear, light voice. Kind, cheerful and easy-going, lively but calm "
                   "everyday conversation, expressive natural reactions. Clean articulation, native Russian pronunciation and "
                   "stress. Not breathy, not squeaky, not a newsreader.",
    # замер образца Киры 05.12: F0 медиана 222 Гц (p10 203, p90 262), разброс 1.8 полутона, плавная речь короткими фразами
    "F3_kira": "A Russian woman's voice, in her mid-twenties. Medium pitch, not high and not low. Gentle, friendly, bright and "
               "soft, with calm, smooth and even intonation without big jumps, a quiet smile in the voice. Relaxed, fluent "
               "everyday conversation in short phrases with light pauses, like a yoga instructor talking to a friend. "
               "Clear native Russian pronunciation and stress. Not breathy, not childish, not dramatic, not a newsreader.",
    # Денис 06.12: E звучит «как иностранец по-русски» → описание по-русски, упор на носителя языка
    "R_rodnoy": "Молодой русский парень лет двадцати семи, коренной москвич, родной язык русский. Уверенный, чёткий голос "
                "средней высоты, живая разговорная речь, как у популярного русского ютубера. Чистое московское произношение, "
                "правильные ударения, естественное аканье, никакого акцента.",
    "D_zhen": "A Russian woman around 28 with a bright, warm, friendly voice. Expressive, witty and lively, with a smile in "
              "the voice and natural emotional intonation, like a popular storyteller. Native Russian pronunciation and "
              "stress, clear consonants. Not breathy, not childish, not a newsreader.",
}


def norm(t):
    t = unicodedata.normalize("NFKC", t).lower().replace("ё", "е")
    return " ".join(re.findall(r"[а-яa-z0-9]+", t))


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    pick = sys.argv[2:] or list(CANDS)
    import torch, soundfile as sf, numpy as np
    from qwen_tts import Qwen3TTSModel
    from faster_whisper import WhisperModel
    asr = WhisperModel(str(M / "faster-whisper-small"), device="cpu", compute_type="int8")

    def score(f, text):
        segs, _ = asr.transcribe(str(f), language="ru", beam_size=4)
        got = norm(" ".join(s.text for s in segs))
        return round(SequenceMatcher(None, norm(text), got).ratio(), 3), got

    kw = dict(device_map="cuda", dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True)
    design = Qwen3TTSModel.from_pretrained(str(M / "Qwen3-TTS-12Hz-1.7B-VoiceDesign"), **kw)
    report = {}
    for c in pick:
        d = out / c; d.mkdir(exist_ok=True)
        best = None
        for seed in (11, 22, 33):
            torch.manual_seed(seed)
            w, sr = design.generate_voice_design(text=REF_TEXT, language="Russian", instruct=CANDS[c],
                                                 max_new_tokens=600, temperature=0.8)
            f = d / f"ref_s{seed}.wav"; sf.write(f, w[0], sr)
            s, _ = score(f, REF_TEXT)
            print(c, "ref seed", seed, "asr", s, flush=True)
            if best is None or s > best[0]:
                best = (s, seed, f)
        (d / "ref.wav").write_bytes(best[2].read_bytes())
        report[c] = {"instruct": CANDS[c], "ref_seed": best[1], "ref_asr": best[0]}
    del design; torch.cuda.empty_cache()

    base = Qwen3TTSModel.from_pretrained(str(M / "Qwen3-TTS-12Hz-1.7B-Base"), **kw)
    for c in pick:
        d = out / c
        prompt = base.create_voice_clone_prompt(ref_audio=str(d / "ref.wav"), ref_text=REF_TEXT, x_vector_only_mode=False)
        rows = []
        for i, (lid, text) in enumerate(LINES):
            best = None
            for k in range(2):
                torch.manual_seed(500 + i * 10 + k)
                a, sr = base.generate_voice_clone(text=text, language="Russian", voice_clone_prompt=prompt,
                                                  max_new_tokens=300, temperature=0.9, top_p=0.95,
                                                  repetition_penalty=1.05)
                f = d / f"{lid}_t{k}.wav"; sf.write(f, np.asarray(a[0], dtype=np.float32), sr)
                s, got = score(f, text)
                if best is None or s > best[0]:
                    best = (s, f, got)
                if s >= 0.9:
                    break
            (d / f"{lid}.wav").write_bytes(best[1].read_bytes())
            rows.append({"id": lid, "text": text, "asr": best[2], "asr_score": best[0]})
            print(c, lid, best[0], best[2], flush=True)
        report[c]["lines"] = rows
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("CAST_DONE")


if __name__ == "__main__":
    main()
