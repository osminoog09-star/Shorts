import sys, importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("cast", "tools/voice_casting/narrator_2026_12/cast.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
d = Path(sys.argv[1])
import torch, numpy as np, soundfile as sf
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained(str(c.M / "Qwen3-TTS-12Hz-1.7B-Base"), device_map="cuda", dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True)
p = m.create_voice_clone_prompt(ref_audio=str(d / "ref.wav"), ref_text=c.REF_TEXT, x_vector_only_mode=False)
for i, (lid, text) in enumerate(c.LINES):
    torch.manual_seed(500 + i * 10)
    a, sr = m.generate_voice_clone(text=text, language="Russian", voice_clone_prompt=p, max_new_tokens=300, temperature=0.9, top_p=0.95, repetition_penalty=1.05)
    sf.write(d / f"{lid}.wav", np.asarray(a[0], dtype=np.float32), sr); print(lid, flush=True)
print("DONE")
