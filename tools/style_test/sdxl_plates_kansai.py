"""SDXL plates for «Аэропорт тонет» (Инженерные парадоксы, hybrid): painted plates, no people. DEN, jacks, plates,
the sinking diagram and numbers are drawn in code on top. Local GPU, offline weights."""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL
OUT = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects/kansai/assets")
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")
STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  "island":   ("aerial view of a long flat artificial island with a huge curved airport terminal roof in the middle of a calm blue bay, bridge to the mainland, mountains in the distance, morning light, teal and sand palette", 6101),
  "terminal": ("inside a huge airport terminal hall, very long curved white steel roof, rows of tall columns, glass wall with runway and sea outside, polished floor, wide flat open floor in the lower third, soft daylight", 6202),
  "basement": ("industrial basement under a building, massive concrete column bases with steel plates and hydraulic machinery, work lights, concrete floor, wide flat open floor in the lower third, teal and orange", 6303),
  "sea":      ("underwater cross-section view of sea floor made of soft grey clay layers under calm water, sunlight rays from above, painterly, horizontal layers", 6404),
}
only = set(sys.argv[1:]); OUT.mkdir(parents=True, exist_ok=True)
for name, (desc, seed) in PLATES.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344, num_inference_steps=32, guidance_scale=6.5,
               generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"plate_{name}.png"); print("saved", name, flush=True)
