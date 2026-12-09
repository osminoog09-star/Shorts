"""SDXL background plates for «Зарплата по минутам» (Мультики M1lash, hybrid): painted city plates, no people.
Pendulum, coins, clock hands and DEN are drawn in code on top. Local GPU, offline weights.
Output: 2d-video/projects/zarplata/assets/plate_*.png"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/zarplata/assets"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open floor across the lower third, modern european city"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "bedroom": ("cozy small apartment bedroom in the morning, unmade bed, window with warm sunrise light, wooden floor, plants, warm golden tones", 3101),
  "cafe":    ("bright coffee shop interior, wooden counter with espresso machine on the left, chalkboard menu without text, big window with street, tiled floor, warm morning light", 3202),
  "office":  ("modern open space office, rows of desks with monitors, big windows with grey city, carpet floor, cool daylight, slightly gloomy", 3303),
  "beach":   ("sunny tropical beach, turquoise sea, palm trees on the right, white sand foreground, clear blue sky, a few clouds", 3404),
}
only = set(sys.argv[1:])
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
