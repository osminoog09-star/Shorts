"""A/B: голос E на движке Chatterbox Multilingual (MIT, локально) против Qwen3 (Денис 05.12: «всё ещё фальшиво»).
Запуск в отдельном окружении: C:/M1lash/venv_chatterbox/Scripts/python.exe tools/voice/humanize/chatterbox_ab.py OUT
Голос берётся с синтетического образца E (не реальный человек). Варианты: эмоциональность 0.5 / 0.75, cfg 0.5 / 0.3.
"""
import sys
from pathlib import Path
import torch
import soundfile as sf
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
REF = "C:/M1lash/Работа/voice_cast_20261205_E/E_uveren/ref.wav"
BOOK = ["Ну! Закрывайся уже!", "В смысле? Я её годами жму!", "А зачем она тогда?", "Всё равно буду жать."]
TALK = ["Ну давай, давай, закрывайся уже!", "Чего? Я её сколько лет жму!", "А нафига она тогда?", "Да пофиг. Всё равно буду жать."]
m = ChatterboxMultilingualTTS.from_local("C:/M1lash/models/chatterbox", "cuda")
for tag, lines, ex, cfg in [("cb1", BOOK, 0.5, 0.5), ("cb2", TALK, 0.5, 0.5), ("cb3", TALK, 0.75, 0.3)]:
    for i, text in enumerate(lines):
        torch.manual_seed(11 + i)
        w = m.generate(text, language_id="ru", audio_prompt_path=REF, exaggeration=ex, cfg_weight=cfg)
        sf.write(str(out / f"{tag}_{i}.wav"), w.squeeze(0).cpu().numpy(), m.sr)
    print(tag, flush=True)
print("CB_DONE", m.sr)
