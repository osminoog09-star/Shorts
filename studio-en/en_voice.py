"""CPU Qwen3 inference. Private profile data is only read from a mounted directory."""
import json
import os
from pathlib import Path
import tempfile
import subprocess

PROFILES = {"fn":"narr", "ff":"fem", "fd":"dictor", "fk":"kubik", "fl":"lera"}


def profile(base, key):
    if key not in PROFILES:
        raise ValueError("Unapproved voice")
    folder = (base / ("voice_ref_fish_"+PROFILES[key])).resolve(strict=True)
    if folder.parent != base.resolve():
        raise ValueError("Profile outside private directory")
    opts = json.loads((folder/"params.json").read_text(encoding="utf-8-sig"))
    if opts["voice_id"] != "m1lash-voice-"+key+"-v1":
        raise ValueError("Profile mismatch")
    return folder/"reference_clean.wav", (folder/"ref_text.txt").read_text(encoding="utf8").strip(), opts["inference"]


def render(model_dir, reference, transcript, params, text, dest):
    import torch
    import soundfile as sf
    import numpy as np
    from qwen_tts import Qwen3TTSModel
    if not 1 <= len(text.strip()) <= 500 or not transcript:
        raise ValueError("Invalid text")
    torch.set_num_threads(min(os.cpu_count() or 1,4))
    torch.manual_seed(733)
    model = Qwen3TTSModel.from_pretrained(str(model_dir),device_map="cpu",dtype=torch.bfloat16,
                                          attn_implementation="eager",local_files_only=True)
    prompt = model.create_voice_clone_prompt(ref_audio=str(reference),ref_text=transcript,x_vector_only_mode=False)
    options = {k:params[k] for k in ("temperature","top_p","repetition_penalty") if k in params}
    waves, sr = model.generate_voice_clone(text=text,language="English",voice_clone_prompt=prompt,
                                          max_new_tokens=min(450,int(params["max_new_tokens"])),**options)
    samples = np.asarray(waves[0], dtype=np.float32)
    if not np.isfinite(samples).all() or len(samples)<sr*0.25 or np.max(np.abs(samples))<0.005:
        raise ValueError("Bad speech output")
    sf.write(str(dest), samples, sr, subtype="PCM_16")


def speak(job, dest):
    if job["channel"]!="UC-ttUN3PMW5tM4xtpRTCFyw" or job["language"]!="en" or job.get("allow_ai") is not True:
        raise ValueError("Speech not permitted")
    model = Path(os.environ["EN_MODEL"]).resolve(strict=True)
    ref = profile(Path(os.environ["EN_PRIVATE"]),job["voice"])
    render(model,*ref,job["speech"],dest)


def smoke():
    # Synthetic test signal. No user recordings and no fallback for real projects.
    from huggingface_hub import snapshot_download
    model = snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base",max_workers=2)
    with tempfile.TemporaryDirectory() as temp:
        ref, dest = Path(temp)/"ref.wav",Path(temp)/"voice.wav"
        line="At sunrise, the river runs quietly past a small town."
        subprocess.run(["espeak-ng","-v","en-us","-s","145","-w",str(ref),line],check=True)
        render(model,ref,line,{"max_new_tokens":90},"The studio is ready.",dest)
        print("CPU Qwen synthesis passed.")


if __name__=="__main__":
    smoke()
