"""Иллюстрации маслом для «Османы на карте» (SDXL локально, офлайн-веса). Подписываются в фильме как «Иллюстрация».
python -I longform/map_ottoman/sdxl_pics.py [имя ...] → films/films/map_ottoman/pics/<имя>.jpg"""
import os, sys, torch
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler, AutoencoderKL
OUT = Path(r"C:/Users/osmin/Desktop/youtube/films/films/map_ottoman/pics"); OUT.mkdir(parents=True, exist_ok=True)
vae = AutoencoderKL.from_pretrained(r"C:/M1lash/models/sdxl-vae-fp16-fix", torch_dtype=torch.float16, local_files_only=True)
pipe = StableDiffusionXLPipeline.from_pretrained(r"C:/M1lash/models/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, local_files_only=True)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.enable_model_cpu_offload()
STYLE = "19th century academic oil painting, orientalist historical painting, dramatic warm light, visible brush strokes, museum quality, cinematic wide composition"
NEG = "text, letters, watermark, signature, logo, frame, modern, photo, 3d render, blurry, deformed faces, extra limbs, flags with text"
PICS = {
  "frontier": ("medieval Anatolian frontier at dusk, horsemen warriors on a hill overlooking a fertile valley with a distant byzantine fortress, dust and golden sky", 5101),
  "gallipoli": ("medieval coastal fortress town after an earthquake, collapsed stone walls and towers by the Dardanelles strait, empty streets, morning mist, ships on the water", 5202),
  "walls": ("massive triple walls of medieval Constantinople under siege, huge bronze cannon firing, smoke and stone dust, ottoman army camp tents, 1453", 5303),




  "ships": ("ottoman galleys being hauled overland on greased wooden logs up a green hill by hundreds of men and oxen, Golden Horn bay below, Constantinople in the distance, 1453", 5404),
  "hussars": ("winged polish hussars cavalry charge down a hill at the siege of Vienna 1683, banners, ottoman camp with tents below, dramatic sky", 5505),
  "malaya": ("grey british battleship leaving Constantinople at dawn in 1922, mosques and minarets silhouette on the skyline, calm Bosphorus, melancholic mood", 5606),
}
only = set(sys.argv[1:])
for name, (desc, seed) in PICS.items():
    if only and name not in only: continue
    img = pipe(f"{STYLE}, {desc}", negative_prompt=NEG, width=1344, height=768, num_inference_steps=34, guidance_scale=6.5,
               generator=torch.Generator("cuda").manual_seed(seed)).images[0]
    img.save(OUT / f"{name}.jpg", quality=92); print("saved", name, flush=True)
