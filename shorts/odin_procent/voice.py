"""Озвучка «Один процент» пятью голосами студии (приватный набор Northlight, только чтение).
fetch -> synth -> save. WAV уходят только в приватный Drive; в ветку qa/odin_procent - одни числа."""
import json, os, re, sys, time, hashlib
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R/"scripts"))
import northlight_tts as nl
import voice_private_io as vp
HERE = Path(__file__).resolve().parent
BUNDLE = "nl3d_luna_v1"; SHA = "69a48eafb6dfb5fb564fce39cb1a02535cc528fed495dca7fe48c28c854d6022"
NUM = Path(os.environ["RUNNER_TEMP"])/"odin_numbers"

def fetch():
    nl.fetch(vp.approved()["voice_out_folder_id"], BUNDLE, {"sha256": SHA})
    L = json.loads((HERE/"lines.json").read_bytes()); k = os.environ.get("SHARD", "")
    if k: L = L[int(k)::4]
    (nl.ROOT/"lines.json").write_text(json.dumps(L, ensure_ascii=False), encoding="utf-8"); nl.validate()

def synth():
    import torch, numpy as np, soundfile as sf, librosa
    from qwen_tts import Qwen3TTSModel
    from faster_whisper import WhisperModel
    from difflib import SequenceMatcher
    norm = lambda s: re.sub("[^а-яa-z0-9]", "", s.lower().replace("ё", "е"))
    torch.set_num_threads(os.cpu_count() or 2)
    lines = nl.validate(); ref = json.loads((nl.ROOT/"registry.json").read_bytes())["reference"]
    asr = WhisperModel(os.environ["WHISPER_LOCAL_PATH"], device="cpu", compute_type="int8")
    # на процессорах без bf16 bfloat16 эмулируется и считается в 5-10 раз дольше
    dt = torch.bfloat16 if "bf16" in Path("/proc/cpuinfo").read_text() else torch.float32; print("dtype", dt, flush=True)
    model = Qwen3TTSModel.from_pretrained(os.environ["QWEN_LOCAL_PATH"], device_map="cpu", dtype=dt,
                                          attn_implementation="eager", local_files_only=True)
    prompts, rows = {}, []
    for i, l in enumerate(lines):
        v = l["voice"]
        if v not in prompts:
            prompts[v] = model.create_voice_clone_prompt(ref_audio=str(nl.ROOT/(v+".wav")), ref_text=ref, x_vector_only_mode=False)
        for t in range(l["takes"]):
            torch.manual_seed(2200+int(l['id'][1:])*100+t); t0 = time.time()
            with torch.inference_mode():
                w, sr = model.generate_voice_clone(text=l["text"], language="Russian", voice_clone_prompt=prompts[v],
                    max_new_tokens=max(60, min(300, 30+len(l["text"])*2)), temperature=.9, top_p=.95, repetition_penalty=1.05)
            print(l['id'], t, 'gen', round(time.time()-t0), 's', flush=True)
            w = np.asarray(w[0], dtype=np.float32); p = nl.OUT/f"{l['id']}_{t}.wav"; sf.write(p, w, sr, subtype="PCM_16")
            segs, _ = asr.transcribe(str(p), language="ru", beam_size=4, condition_on_previous_text=False, word_timestamps=True)
            words = [[x.word.strip(), round(x.start, 2), round(x.end, 2)] for s in segs for x in (s.words or [])]
            got = " ".join(x[0] for x in words)
            y = librosa.resample(w, orig_sr=sr, target_sr=16000)
            f0, vo, _ = librosa.pyin(y, fmin=75, fmax=600, sr=16000, frame_length=1024, hop_length=160)
            f0 = f0[vo & ~np.isnan(f0)]
            n = int(16000/30); env = [round(float(np.sqrt((y[k:k+n]**2).mean())), 3) for k in range(0, len(y), n)]
            rows.append(dict(id=l["id"], take=t, voice=v, dur=round(len(w)/sr, 3), asr=got,
                score=round(SequenceMatcher(None, norm(l["text"]), norm(got)).ratio(), 3), words=words,
                f0=round(float(np.median(f0)), 1) if len(f0) else 0,
                f0std=round(float(np.std(12*np.log2(f0/np.median(f0)))), 2) if len(f0) > 10 else 0, env=env))
        print(i+1, "/", len(lines), flush=True)
    NUM.mkdir(exist_ok=True); (NUM/"takes.json").write_text(json.dumps(rows, ensure_ascii=False))

def save():
    tok = vp.refresh_access_token(os.environ)
    fid = nl.make_folder(vp.approved()["voice_out_folder_id"], "odin_procent_audio_"+os.environ.get("SHARD", "all"), tok)
    ids = {}
    for p in sorted(nl.OUT.glob("*.wav")): vp.upload_file(fid, p, tok)
    (NUM/"voice_folder.txt").write_text(fid)
    print("Private takes stored")

{"fetch": fetch, "synth": synth, "save": save}[sys.argv[1]]()
