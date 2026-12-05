"""SDXL background plates for M1lash Lab experiment 1: style S3 comics/stickers.
One fixed STYLE phrase for every plate (arkentikov-guides rule: change one word and the cartoon changes).
DEN and the cat are drawn in code on top. Local GPU, offline weights.
Output: 2d-video/projects/lab_shagi/assets/plate_*.png"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/lab_shagi/assets"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "comic book panel background, bold thick black ink outlines, flat bright saturated colors, halftone dot shading, pop art comics, clean cel shading, no people, eye level, flat floor across the lower third"
NEG = "people, person, man, woman, child, character, figure, face, cat, animal, text, letters, speech bubble, watermark, logo, photo, 3d render, blurry, gradient mesh, painterly"
PLATES = {
  "room":  ("cozy modern apartment living room, big comfy orange sofa with cushions, coffee table with chips and a soda can, tv on the wall, floor lamp, window with evening city", 4101),
  "hall":  ("long narrow apartment hallway with wooden floor, doors on both sides, coat rack, shoes, rug, strong perspective toward a far window", 4202),
  "sofa":  ("close view of a big comfy orange sofa with cushions and a crumpled blanket, chips bag, remote control, living room wall with framed pictures behind", 4303),
}
only = set(sys.argv[1:])
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
