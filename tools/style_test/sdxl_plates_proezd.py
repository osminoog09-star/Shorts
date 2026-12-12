"""SDXL background plates for «Передайте за проезд» (Мультики M1lash, hybrid): painted plates, no people.
DEN, the support bot panel, phones and clocks are drawn in code on top. Local GPU, offline weights.
Usage: python sdxl_plates_tipscreen.py [name ...]"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/proezd/assets")
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open floor across the lower third, russian city minibus interior"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "bus": ("interior of a russian yellow minibus marshrutka seen from the front seats, rows of worn seats, handrails, small windows with grey city street, coin tray near the driver, fringe curtain, daylight", 7501),
  "front": ("front part of a russian minibus marshrutka, driver seat and big steering wheel, dashboard with an icon and coins, windshield with city road and traffic, fringe curtains", 7502),
  "evening": ("interior of a russian yellow minibus marshrutka in the evening, rows of empty worn seats, handrails, windows with city lights, warm interior lamps", 7503),
}
only = set(sys.argv[1:])
OUT.mkdir(parents=True, exist_ok=True)
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
