"""SDXL background plate (no people) for the hybrid test: painted snowy street, 768x1344 -> used behind code-drawn characters."""
import os, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")
prompt = ("2D animated film background painting, hand-drawn illustration, empty snowy city sidewalk seen from the side, "
          "row of old brick shop fronts with glowing warm windows and striped awnings, lamp post, snow banks, "
          "warm golden winter afternoon light, soft painterly shading, clean lines, no people, eye level, wide flat ground in the lower third")
neg = "people, person, man, woman, character, figure, crowd, text, watermark, logo, photo, 3d render"
for seed in (101, 202):
    img = pipe(prompt, negative_prompt=neg, width=768, height=1344, num_inference_steps=30, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(rf"C:/M1lash/Работа/style_test/bg_{seed}.png"); print("saved", seed, flush=True)
