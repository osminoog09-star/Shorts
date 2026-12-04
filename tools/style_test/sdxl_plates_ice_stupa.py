"""SDXL background plates for «Ледяная ступа» (Инженерные парадоксы #1, hybrid style): painted Ladakh plates, no people.
Pipe, fountain, ice cone and DEN are drawn in code on top. Local GPU, offline weights.
Output: 2d-video/projects/ice_stupa/assets/plate_*.png"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/ice_stupa/assets"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open ground across the lower third, Ladakh Himalaya high mountain desert"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, car, text, letters, watermark, logo, photo, 3d render, blurry, trees, forest, green grass"
PLATES = {
  "night":   ("frosty winter night, deep navy blue sky full of stars, dark barren ochre mountains with snow caps, empty frozen field with thin snow, tiny distant village with flat-roof white houses and a few warm windows", 1101),
  "desert":  ("bright winter day, clear deep blue sky, huge bare brown and ochre mountains, dry dusty valley with stone walls and empty brown terraced fields, flat-roof white houses with colorful prayer flags", 1202),
  "glacier": ("distant high snowy peaks with a white glacier between them, cold clear sky, below a dry brown valley with empty cracked fields, bare ochre slopes", 1303),
  "slope":   ("long bare mountain slope descending from snowy peaks down to a small village at the bottom, winter late afternoon, cold blue shadows, ochre rock, thin snow", 1404),
  "dawn":    ("winter dawn, sky glowing pale orange and violet above dark mountains, frozen empty field with frost, a few colorful prayer flags on a line at the side", 1505),
  "spring":  ("spring morning, warm sunlight, fresh bright green barley fields with an irrigation ditch, brown mountains with melting snow, blue sky, prayer flags", 1606),
}
only = set(sys.argv[1:])
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG if name != "spring" else NEG.replace(", green grass", ""), width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
