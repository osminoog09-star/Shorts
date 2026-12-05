"""A/B «меньше нейросети» (Денис 05.12: «слишком чувствуется, что нейросеть сделала»), фразы «Кнопки-обманки».
v1 как сейчас (клон E, t0.9) · v2 спокойнее сэмплинг (t0.7, top_p 0.85) · v3 = v2 + разговорный текст.
Живой микс (комната, микрофон, шум, компрессия) накладывается отдельно в mix.sh."""
import sys
from pathlib import Path
sys.path.insert(0, "scripts"); import studio_voice_tts as T
import torch, numpy as np, soundfile as sf
from qwen_tts import Qwen3TTSModel
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
BOOK = ["Ну! Закрывайся уже!", "В смысле? Я её годами жму!", "А зачем она тогда?", "Всё равно буду жать."]
TALK = ["Ну давай, давай, закрывайся уже!", "Чего? Я её сколько лет жму!", "А нафига она тогда?", "Да пофиг. Всё равно буду жать."]
m = Qwen3TTSModel.from_pretrained(str(T.M / "Qwen3-TTS-12Hz-1.7B-Base"), device_map="cuda", dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True)
p = m.create_voice_clone_prompt(ref_audio=str(T.REF / "reference_clean.wav"), ref_text=(T.REF / "ref_text.txt").read_text(encoding="utf-8").strip(), x_vector_only_mode=False)
for tag, lines, t, tp in [("v1", BOOK, 0.9, 0.95), ("v2", BOOK, 0.7, 0.85), ("v3", TALK, 0.7, 0.85)]:
    for i, text in enumerate(lines):
        torch.manual_seed(77 + i)
        a, sr = m.generate_voice_clone(text=text, language="Russian", voice_clone_prompt=p, max_new_tokens=300, temperature=t, top_p=tp, repetition_penalty=1.05)
        sf.write(out / f"{tag}_{i}.wav", np.asarray(a[0], dtype=np.float32), sr)
    print(tag, flush=True)
