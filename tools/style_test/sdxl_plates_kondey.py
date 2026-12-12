"""SDXL background plates for «Кондиционер» (Мультики M1lash, hybrid): painted plates, no people.
DEN, the support bot panel, phones and clocks are drawn in code on top. Local GPU, offline weights.
Usage: python sdxl_plates_tipscreen.py [name ...]"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/kondey/assets")
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open floor across the lower third, modern office"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "office": ("small open-space office, two desks facing each other with monitors and keyboards, potted plant, white air conditioner unit high on the wall, window with winter city, bright fluorescent light, grey carpet floor", 7401),
  "cold": ("the same small office frozen, frost on the window, icicles hanging from the air conditioner on the wall, blue cold light, snow on the desks and monitors, grey carpet floor", 7402),
  "hot": ("the same small office overheated, orange hot light, heat haze, wilted potted plant, sun glare through the window, grey carpet floor", 7403),
}
only = set(sys.argv[1:])
OUT.mkdir(parents=True, exist_ok=True)
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
