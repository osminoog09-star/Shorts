"""SDXL background plates for «Будь добрым просто так» (hybrid style): painted winter street blocks (no people) + night entrance.
Local GPU, offline weights. Output: 2d-video/projects/dobro/assets/plate_*.png"""
import os, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/dobro/assets"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat snowy sidewalk across the lower third"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, car, text, letters, sign text, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "street_e": ("small snowy city park with a wooden bench, fir trees with snow, low fence, old houses behind, warm golden winter afternoon light", 707),
  "street_f": ("corner of a street with a red brick pizzeria and a flower shop, big warm windows, striped awning, snow banks, warm golden winter afternoon light", 808),
}
for name, (desc, seed) in PLATES.items():
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344, num_inference_steps=32, guidance_scale=6.5,
               generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
