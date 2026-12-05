"""Найти в микрофонной дорожке игр Дениса (C:/M1lash/private/voice_ref_live/mic_*.wav) чистые живые куски речи 8–15 с
для образца ICL (Денис 06.12: голос E «как иностранец говорит по-русски» → нужен образец носителя языка).
Пишет candidates.json: начало, длина, текст, уверенность ASR, разброс высоты. Приватно, в git не идёт."""
import json, sys
from pathlib import Path
import numpy as np, librosa
from faster_whisper import WhisperModel
src = Path(sys.argv[1]); out = Path(sys.argv[2])
asr = WhisperModel("C:/M1lash/models/faster-whisper-small", device="cpu", compute_type="int8")
segs, _ = asr.transcribe(str(src), language="ru", vad_filter=True, beam_size=3, condition_on_previous_text=False)
segs = [s for s in segs if s.no_speech_prob < 0.3 and s.avg_logprob > -0.6]
y, sr = librosa.load(str(src), sr=16000)
cands, i = [], 0
while i < len(segs):  # склеиваем соседние фразы с паузами < 0.8 с в окна 8–15 с
    j, st = i, segs[i].start
    while j + 1 < len(segs) and segs[j + 1].start - segs[j].end < 0.8 and segs[j + 1].end - st <= 15: j += 1
    en = segs[j].end
    if 8 <= en - st <= 15:
        part = y[int(st * sr):int(en * sr)]
        f0, v, _ = librosa.pyin(part, fmin=75, fmax=400, sr=sr, frame_length=1024, hop_length=160)
        f0 = f0[v & ~np.isnan(f0)]
        cands.append({"start": round(st, 2), "dur": round(en - st, 2), "text": " ".join(s.text.strip() for s in segs[i:j + 1]),
                      "logprob": round(float(np.mean([s.avg_logprob for s in segs[i:j + 1]])), 3),
                      "f0_std": round(float(np.std(12 * np.log2(f0 / np.median(f0)))), 2) if len(f0) > 50 else 0,
                      "peak_db": round(float(20 * np.log10(np.abs(part).max() + 1e-9)), 1)})
    i = j + 1
cands.sort(key=lambda c: (c["logprob"] > -0.4) * 10 + c["f0_std"], reverse=True)
out.write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")
print("CANDS", len(cands))
for c in cands[:8]: print(c)
