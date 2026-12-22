"""Сведение: голоса (приватный Drive) + bed.wav + немое тело -> готовый MP4 в приватный Drive; числа проверки -> ветка."""
import json, os, re, subprocess, sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R/"scripts"))
import voice_private_io as vp
H = Path(__file__).resolve().parent; W = Path(os.environ["RUNNER_TEMP"])/"odin_mix"; Q = W/"qa"; SR = 48000
API = "https://www.googleapis.com/drive/v3/files"

def sh(*a, **k): return subprocess.run([str(x) for x in a], check=True, capture_output=True, **k)

def fetch():
    Q.mkdir(parents=True, exist_ok=True); (W/"v").mkdir(exist_ok=True)
    P = json.loads((H/"plan.json").read_text()); tok = vp.refresh_access_token(os.environ); hd = {"Authorization": "Bearer "+tok}
    ids = {}
    for d in P["voice_folders"]:
        q = urlencode({"q": f"'{d}' in parents and trashed=false", "fields": "files(id,name)", "pageSize": 200})
        ids.update({f["name"]: f["id"] for f in json.load(urlopen(Request(API+"?"+q, headers=hd), timeout=60))["files"]})
    for l in P["lines"]:
        n = f"{l['id']}_{l['take']}.wav"
        (W/"v"/n).write_bytes(urlopen(Request(f"{API}/{ids[n]}?alt=media", headers=hd), timeout=90).read())
    print("voices", len(P["lines"]))

def mix():
    import numpy as np, soundfile as sf
    P = json.loads((H/"plan.json").read_text()); D = P["dur"]; N = int(round(D*SR)); vo = np.zeros(N)
    rep = []
    for l in P["lines"]:
        src = W/"v"/f"{l['id']}_{l['take']}.wav"; o = W/"v"/f"{l['id']}.f32"
        z, zr = sf.read(src); a, b = l["a"], l["b"]; f8 = int(.008*zr)
        parts = [z[int(a*zr):int(l["cut"][0]*zr)], z[int(l["cut"][1]*zr):int(b*zr)]] if l.get("cut") else [z[int(a*zr):int(b*zr)]]
        for y in parts: y[:f8] *= np.linspace(0, 1, f8); y[-f8:] *= np.linspace(1, 0, f8)
        src = W/"v"/f"{l['id']}_cut.wav"; sf.write(src, np.concatenate(parts), zr, subtype="FLOAT")
        af = f"atempo={l['rate']},aresample={SR}," \
             "highpass=f=85,equalizer=f=280:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.1:g=3,treble=g=1.5:f=8000," \
             "acompressor=threshold=-24dB:ratio=3.2:attack=4:release=90:makeup=2"
        sh("ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ac", "1", "-f", "f32le", o)
        x = np.fromfile(o, "<f4").astype(float); f = int(.05*SR)
        r = np.array([np.sqrt((x[i:i+f]**2).mean()) for i in range(0, max(1, len(x)-f), f)]); act = r[r > r.max()*.15]
        x *= .165*l.get("gain", 1)/np.sqrt((act**2).mean()); x = np.tanh(x*1.05)/1.05
        k = min(len(x)//4, int(.006*SR)); x[:k] *= np.linspace(0, 1, k); k = min(len(x)//4, int(.03*SR)); x[-k:] *= np.linspace(1, 0, k)
        if l["id"] == "l15":
            y = np.zeros(len(x)+int(.5*SR)); y[:len(x)] = x
            for d, g in ((.061, .26), (.103, .19), (.167, .13), (.241, .08), (.33, .05)): i = int(d*SR); y[i:i+len(x)] += x*g
            x = y
        i = int(l["start"]*SR); x = x[:N-i]; vo[i:i+len(x)] += x; rep.append([l["id"], round(len(x)/SR, 2)])
    bed, _ = sf.read(H/"bed.wav"); bed = np.vstack([bed, np.zeros((N, 2))])[:N]
    r = lambda x: round(float(20*np.log10(np.sqrt((x**2).mean())+1e-9)), 1)
    m = np.zeros(N, bool)
    for l in P["lines"]: m[int(l["start"]*SR):int((l["start"]+l["len"])*SR)] = 1
    lv = {"voice": r(vo[m]), "bed_under_voice": r(bed[m]), "bed_alone": r(bed[~m])}
    out = bed*P.get("bed_gain", 1)+vo[:, None]; sf.write(W/"mix.wav", out, SR, subtype="FLOAT")
    j = subprocess.run(["ffmpeg", "-hide_banner", "-i", W/"mix.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    a = json.loads(j[j.rindex("{"):j.rindex("}")+1]); g = -14-float(a["input_i"])
    F = W/"M1lash_Odin_procent.mp4"
    sh("ffmpeg", "-v", "error", "-y", "-i", R/P["body"], "-i", W/"mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
       "-af", f"volume={g}dB,alimiter=limit=0.80:attack=3:release=60:level=disabled", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest", "-movflags", "+faststart", F)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", F, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr[-700:]
    sh("ffmpeg", "-v", "error", "-xerror", "-i", F, "-f", "null", "-")
    pr = json.loads(sh("ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,duration", "-of", "json", F).stdout)
    asr = ""
    try:
        from faster_whisper import WhisperModel
        s, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(str(F), language="ru", beam_size=5, condition_on_previous_text=False, vad_filter=False)
        asr = [[round(x.start, 2), round(x.end, 2), x.text.strip()] for x in s]
    except Exception as ex: asr = "ASR: "+str(ex)[:200]
    sh("ffmpeg", "-v", "error", "-y", "-i", F, "-filter_complex", "showwavespic=s=1600x240:split_channels=0", "-frames:v", "1", Q/"wave.png")
    (Q/"report.json").write_text(json.dumps(dict(levels=lv, gain_db=round(g, 2), ebur=e, probe=pr, asr=asr, lines=rep, bytes=F.stat().st_size), ensure_ascii=False, indent=1))
    print("mix ok", lv, g)

{"fetch": fetch, "mix": mix}[sys.argv[1]]()
