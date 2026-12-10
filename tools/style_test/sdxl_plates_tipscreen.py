"""SDXL background plates for «Tip screen» (EN original for M1lash93eng, hybrid style): painted plates, no people.
DEN, the barista, tablets, the fridge screen and phones are drawn in code on top. Local GPU, offline weights.
Usage: python sdxl_plates_tipscreen.py [name ...]"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/tipscreen/assets")
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open floor across the lower third, small american town"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "cafe":    ("cozy american coffee shop interior, wooden counter across the middle, espresso machine, chalkboard menu without text, pastry display, hanging warm lamps, morning sunlight, wooden floor", 5101),
  "store":   ("supermarket self-checkout area, row of self-checkout kiosks with blank screens and bagging shelves, bright fluorescent light, shelves with colorful groceries in the background, glossy tiled floor", 5202),
  "kitchen": ("small modern apartment kitchen in the evening, counters and cabinets, window with dusk sky, warm under-cabinet lights, empty wall space on the right side, tiled floor", 5303),
}
only = set(sys.argv[1:])
OUT.mkdir(parents=True, exist_ok=True)
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
