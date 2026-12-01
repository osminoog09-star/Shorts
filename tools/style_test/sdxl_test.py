"""Local SDXL style test (RTX 4080): one scene of «Будь добрым просто так» in a hand-drawn 2D film-still look.
Writes 4 variants (seeds) to C:/M1lash/Работа/style_test/sdxl_*.png. Offline, local weights only."""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["DIFFUSERS_DISABLE_TELEMETRY"] = "1"
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL
from pathlib import Path

OUT = Path(r"C:/M1lash/Работа/style_test"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
pipe.to("cuda"); pipe.enable_vae_slicing()

prompt = ("2D animated film still, hand-drawn cel animation, stylized illustration, "
          "tall lanky young man with messy black hair, red-orange hoodie, long green knitted scarf, green beanie, "
          "kicking a manhole cover shut on a snowy city sidewalk, a girl in a pink coat walking while looking at her phone, "
          "warm golden winter afternoon light, glowing shop windows with awnings, light snowfall, "
          "flat painterly shading, clean lines, soft rim light, cinematic composition, vertical frame")
neg = "photo, photorealistic, 3d render, cgi, realistic skin, deformed hands, extra limbs, text, watermark, logo, blurry, lowres"
for seed in (11, 22, 33, 44):
    g = torch.Generator("cuda").manual_seed(seed)
    img = pipe(prompt, negative_prompt=neg, width=768, height=1344, num_inference_steps=30, guidance_scale=6.5, generator=g).images[0]
    img.save(OUT / f"sdxl_{seed}.png"); print("saved", seed, flush=True)
