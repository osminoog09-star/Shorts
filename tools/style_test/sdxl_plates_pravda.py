"""SDXL background plates for «Честная колонка» (hybrid style): painted apartment interiors, no people.
DEN and the smart speaker are drawn in code on top. Local GPU, offline weights.
Output: 2d-video/projects/pravda/assets/plate_*.png"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/pravda/assets"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, interior of a small cozy apartment, flat floor across the lower third"
NEG = "people, person, man, woman, child, character, figure, face, animal, text, letters, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "kitchen":  ("small kitchen in a soviet-era apartment, morning sunlight through a window with a radiator below it, tiled wall, stove with a pot, wooden table near the wall, fridge with magnets, warm light", 2101),
  "hallway":  ("narrow apartment hallway with a tall mirror on the wall, coat hooks with jackets, shoe rack, warm lamp light, wooden door, patterned wallpaper", 2202),
  "evening":  ("small kitchen in a soviet-era apartment at evening, dark blue window with city lights, warm yellow lamp over a wooden table, tiled wall, stove", 2303),
}
only = set(sys.argv[1:])
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
