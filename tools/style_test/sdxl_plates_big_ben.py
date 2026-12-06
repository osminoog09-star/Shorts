"""SDXL background plates for «Биг-Бен и монетка» (Инженерные парадоксы, hybrid style): painted London plates, no people.
Pendulum, coins, clock hands and DEN are drawn in code on top. Local GPU, offline weights.
Output: 2d-video/projects/big_ben/assets/plate_*.png"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/big_ben/assets"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open floor or pavement across the lower third, London"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, car, bus, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "dusk":     ("Westminster gothic clock tower with a huge glowing clock face rising on the right, golden sunset dusk sky, river Thames embankment stone pavement with old iron lamp posts, warm and cool contrast", 2101),
  "night":    ("night, tall gothic clock tower with a brightly lit clock face against a deep blue night sky, river with reflections, stone bridge, empty embankment pavement in foreground", 2202),
  "gears":    ("inside a Victorian clock mechanism room, huge brass gears and iron frames, wooden plank floor, warm lamp light, dust in the air, dark brick walls", 2303),
  "shaft":    ("inside a tall narrow brick shaft of an old clock tower, dim warm light from above, iron ladder on the wall, wooden platform floor, vertical composition, empty middle", 2404),
  "face":     ("behind a giant backlit clock face from inside the tower, glowing translucent opal glass panels in an iron frame, night city lights faintly visible, narrow iron walkway floor", 2505),
}
only = set(sys.argv[1:])
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
