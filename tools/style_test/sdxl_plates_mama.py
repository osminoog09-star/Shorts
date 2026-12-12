"""SDXL background plates for «Мама по видео» (Мультики M1lash, hybrid): painted plates, no people.
DEN, the support bot panel, phones and clocks are drawn in code on top. Local GPU, offline weights.
Usage: python sdxl_plates_tipscreen.py [name ...]"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/mama/assets")
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open floor across the lower third, russian apartment"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "room": ("small bedroom of a young man in a city apartment in the evening, unmade bed, desk with laptop, poster on the wall, window with dusk sky, warm lamp light, wooden floor, single continuous view", 7317),
  "mom": ("cozy kitchen of an elderly woman in a russian apartment, lace curtains, flowers on the windowsill, old fridge with magnets, teapot on the table, chandelier on the ceiling, warm daylight", 7302),
  "night": ("the same small bedroom of a young man late at night, dark window with city lights, only the glow of a phone screen, deep blue shadows, unmade bed", 7303),
}
only = set(sys.argv[1:])
OUT.mkdir(parents=True, exist_ok=True)
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
