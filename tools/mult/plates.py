"""SDXL background plates for a 2d-video cartoon, from the project's story/plates.json (replaces per-film copies of sdxl_plates_*.py).
story/plates.json: {"setting": "russian city minibus interior",
                    "plates": {"bus": ["interior of a yellow minibus, rows of worn seats ...", 7501], ...}}
Painted plates only, no people: DEN and the other heroes are drawn in code on top. Local GPU, offline weights.
Usage: python -X utf8 tools/mult/plates.py <slug> [name ...]"""
import json, os, sys
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
import torch
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

P = Path(__file__).resolve().parents[2] / "2d-video/projects" / sys.argv[1]
spec = json.loads((P / "story/plates.json").read_text(encoding="utf-8"))
OUT = P / "assets"; OUT.mkdir(parents=True, exist_ok=True)
# "single continuous view" + split/diptych in NEG: the 12.12 «mama» room came out as two panels without them
STYLE = ("2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, "
         "eye level, single continuous view, wide flat open floor across the lower third, " + spec.get("setting", ""))
NEG = ("people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, "
       "blurry, split screen, diptych, two panels, collage, frame border")
only = set(sys.argv[2:])
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16,
                                                 variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")
for name, (desc, seed) in spec["plates"].items():
    if only and name not in only: continue
    im = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344, num_inference_steps=32, guidance_scale=6.5,
              generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    im.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
