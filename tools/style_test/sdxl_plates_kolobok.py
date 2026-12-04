"""SDXL background plates for «Кощей и Колобок: карманчик» (hybrid style, talking fairy-tale heroes trial).
One fixed STYLE phrase for every plate (arkentikov-guides rule: change one word and the cartoon changes).
Koschei and Kolobok are drawn in code on top. Local GPU, offline weights.
Output: 2d-video/projects/kolobok/assets/plate_*.png"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/kolobok/assets"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "vintage hand-drawn russian fairy tale cartoon background, gouache and watercolor painting, slightly wobbly ink outlines, warm muted palette, subtle paper grain, no people, eye level, flat ground across the lower third"
NEG = "people, person, man, woman, child, character, figure, face, animal, text, letters, watermark, logo, photo, 3d render, blurry, modern buildings"
PLATES = {
  "market":  ("fairy-tale village market in old rus at golden hour, wooden stall with a carved roof, blue denim jeans hanging on a rope above the counter, bagels and lanterns, birch trees and an onion-dome church far away", 3101),
  "stall":   ("close view of a wooden market counter in old rus, folded blue denim jeans and a few old pocket watches on the counter, carved wooden posts, hanging lanterns, warm golden hour light", 3202),
  "castle":  ("dark stone hall of an evil sorcerer castle, tall gothic window with green moonlight, iron chest on the floor, candles, cobwebs, gloomy green and purple shadows", 3303),
}
only = set(sys.argv[1:])
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
