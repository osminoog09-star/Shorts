"""SDXL background plates for «Уже выхожу» and «Есть минутка?» (Мультики M1lash, hybrid): painted plates, no people.
DEN, the friend, the boss, phones and clocks are drawn in code on top. Local GPU, offline weights.
Usage: python sdxl_plates_vyhozhu_minutka.py [name ...]"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL

BASE = Path(r"C:/Users/osmin/Desktop/youtube/2d-video/projects")
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to("cuda")

STYLE = "2D animated film background painting, hand-drawn illustration with clean ink lines, soft painterly shading, no people, eye level, wide flat open floor across the lower third, modern european city"
NEG = "people, person, man, woman, child, character, figure, crowd, animal, text, letters, numbers, watermark, logo, photo, 3d render, blurry"
PLATES = {
  ("vyhozhu", "cinema"):   ("night city street in front of a cinema entrance, glowing marquee lights with blank posters, wet sidewalk reflecting neon, purple and orange night", 4101),
  ("vyhozhu", "lobby"):    ("cinema lobby interior, popcorn counter with glowing lights, red carpet floor, blank movie posters on walls, warm dim light", 4202),
  ("vyhozhu", "hall"):     ("dark movie theater hall, rows of red velvet seats, big glowing white screen in the background, blue light beams, carpet aisle", 4303),
  ("vyhozhu", "bedroom"):  ("messy small bedroom at night, unmade bed with blanket, clothes on a chair, dark window with city lights, blue moonlight, wooden floor", 4404),
  ("vyhozhu", "bathroom"): ("small cozy colorful bathroom, mint green and peach tiles, shower with glass door and steam, mirror, orange towels on a rail, warm yellow light, tiled floor, full color", 4511),
  ("minutka", "office"):   ("modern open space office at sunset, desks with monitors, exit door with green sign on the left, big windows with orange evening sky, carpet floor", 4606),
  ("minutka", "boss"):     ("manager's office, big desk, large empty whiteboard on the wall, bookshelf, window with city, leather chair, carpet floor, cool light", 4707),
  ("minutka", "night"):    ("open space office late at night, dark windows with city lights, desk lamps glowing, empty desks with monitors, blue darkness, carpet floor", 4808),
}
only = set(sys.argv[1:])
for (proj, name), (desc, seed) in PLATES.items():
    if only and name not in only and proj not in only: continue
    out = BASE / proj / "assets"; out.mkdir(parents=True, exist_ok=True)
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=768, height=1344,
               num_inference_steps=32, guidance_scale=6.5, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(out / f"plate_{name}.png"); print("saved", proj, name, flush=True)
