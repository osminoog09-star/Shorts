"""Private multi-speaker ICL for the 5 approved synthetic M1lash studio voices.
Private input zip: registry.json, lines.json and the 5 original reference WAVs.
Run in three stages to isolate Drive authorization from inference. No fallback.
"""
import hashlib, io, json, os, re, sys, zipfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from voice_private_io import approved, refresh_access_token, make_folder, upload_file

PROFILES = {
    "fn": "99c84887155d59b6500483a7d79b287d2f5fc5f01a4f74c355f6c3cd1ad73e58",
    "ff": "2463a12b4c89444a3fd8d429bf311f843a3e390a78e24d96c9fc3e4db7dc007b",
    "fd": "60453b84d2f82c0c0ca90d971aad185d4ce06d7d86a5f9141ec7df2c463498a1",
    "fk": "7a855bb00573d8e9aa9f035608eb67af054a4dac443854bc2343e6266883301e",
    "fl": "532f6b0cf6dec386923ff246ecef8dbadbd140c117e98dd41cb5a2a72caea7a2"
}
ROOT = Path(os.environ["RUNNER_TEMP"]) / "northlight-private"
OUT = ROOT / "out"
DRIVE = "https://www.googleapis.com/drive/v3/files"
def check(ok, err):
    if not ok:
        raise SystemExit(err)

def get(url, token, upper=4000000):
    try:
        with urlopen(Request(url, headers={"Authorization":"Bearer "+token}), timeout=90) as r:
            b = r.read(upper+1)
        check(len(b) <= upper, "Size limit exceeded")
        return b
    except HTTPError as e:
        raise SystemExit("Private Drive HTTP %s" % e.code) from None
    except URLError:
        raise SystemExit("Private Drive unavailable") from None

def fetch(parent, name, job):
    token = refresh_access_token(os.environ)
    query = f"'{parent}' in parents and name = '{name}.zip' and trashed = false"
    data = json.loads(get(DRIVE+"?"+urlencode({"q":query, "fields":"files(id,shared,ownedByMe,parents)"}),token))
    files = data["files"]
    check(len(files)==1, "Expected one private voice bundle")
    f = files[0]
    check(f.get("shared") is False and f.get("ownedByMe") and f.get("parents")==[parent]
          and re.fullmatch(r"[a-zA-Z0-9_-]+",f["id"]), "Input must be private")
    b = get(DRIVE+"/"+f["id"]+"?alt=media",token)
    check(hashlib.sha256(b).hexdigest()==job["sha256"], "Bundle integrity failure")
    ROOT.mkdir(mode=0o700)
    OUT.mkdir(mode=0o700)
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for path in ["lines.json","registry.json"]+[k+".wav" for k in PROFILES]:
            check(z.getinfo(path).file_size <= (800000 if path.endswith(".wav") else 64000),"Asset too large")
            data = z.read(path)
            if path.endswith(".wav"):
                check(hashlib.sha256(data).hexdigest()==PROFILES[path[:2]],"Unapproved reference")
            (ROOT/path).write_bytes(data)
    validate()

def validate():
    lines = json.loads((ROOT/"lines.json").read_bytes())
    check(1<=len(lines)<=60 and len({l["id"] for l in lines})==len(lines),"Expected 1..60 unique lines")
    for l in lines:
        check(re.fullmatch(r"[a-z0-9_]{2,36}",l["id"]) and l["voice"] in PROFILES
              and 1<=len(l["text"])<=220 and l["takes"] in (1,2,3),"Bad utterance")
    return lines

def synth():
    import torch, numpy as np, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    from faster_whisper import WhisperModel
    from difflib import SequenceMatcher
    def norm(s):
        return re.sub("[^а-яa-z0-9]", "", s.lower().replace("ё","е"))
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    lines = validate()
    transcript = json.loads((ROOT/"registry.json").read_bytes())["reference"]
    asr = WhisperModel(os.environ["WHISPER_LOCAL_PATH"], device="cpu", compute_type="int8",cpu_threads=2)
    model = Qwen3TTSModel.from_pretrained(os.environ["QWEN_LOCAL_PATH"],device_map="cpu",
            dtype=torch.bfloat16,attn_implementation="eager",local_files_only=True)
    prompts, results = {}, []
    for i, line in enumerate(lines):
        voice, text = line["voice"], line["text"]
        if voice not in prompts:
            prompts[voice] = model.create_voice_clone_prompt(ref_audio=str(ROOT/(voice+".wav")),
                                              ref_text=transcript,x_vector_only_mode=False)
        for t in range(3):
            seed = 733+i*100+t
            torch.manual_seed(seed)
            with torch.inference_mode():
                w,sr = model.generate_voice_clone(text=text,language="Russian",voice_clone_prompt=prompts[voice],
                            max_new_tokens=max(52,min(300,24+len(text)*2)),temperature=.85,top_p=.95,repetition_penalty=1.05)
            path = OUT / (line["id"]+"_"+str(t)+".wav")
            wave = np.asarray(w[0], dtype=np.float32)
            sf.write(path,wave,sr,subtype="PCM_16")
            segs,_ = asr.transcribe(str(path),language="ru",beam_size=4,condition_on_previous_text=False)
            got = " ".join(s.text.strip() for s in segs)
            score = SequenceMatcher(None,norm(text),norm(got)).ratio()
            dur = round(len(wave)/sr,3)
            results.append(dict(file=path.name,voice=voice,seed=seed,seconds=dur,asr=got,
                          score=round(score,3),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            if t+1>=line["takes"] and (len(norm(text))<8 or (score>=.94 and len(norm(text))/max(.05,dur)>7.1)):
                break
        print("Studio line %d / %d" % (i+1,len(lines)),flush=True)
    (OUT/"takes.json").write_text(json.dumps(results,ensure_ascii=False),encoding="utf-8")

def save(parent,name):
    token = refresh_access_token(os.environ)
    folder = make_folder(parent,name+"_audio",token)
    for path in sorted(OUT.glob("*.wav"))+[OUT/"takes.json"]:
        upload_file(folder,path,token)
    print("Private takes stored")

def main():
    jobpath = os.environ["JOB_FILE"]
    check(re.fullmatch(r"jobs/northlight/[a-z][a-z0-9_]{2,48}\.json", jobpath),"Invalid job filename")
    name = Path(jobpath).stem
    job = json.loads(Path(jobpath).read_bytes())
    check(job["job_id"] == name and re.fullmatch("[a-f0-9]{64}",job["sha256"]),"Bad job")
    parent = approved()["voice_out_folder_id"]
    mode = sys.argv[1]
    if mode=="fetch":
        fetch(parent,name,job)
    elif mode=="synth":
        synth()
    elif mode=="save":
        save(parent,name)
    else:
        raise SystemExit("Expected fetch/synth/save")

if __name__=="__main__":
    main()
