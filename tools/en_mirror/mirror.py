"""EN mirror of a RU 2d-video cartoon (owner 05.12.2026: every RU video gets an English twin at the same time).

Spec: tools/en_mirror/specs/<slug>.json
  {"slug": "girl", "title": "...", "strings": {"RU literal": "EN literal"},   # replaced inside scenes/*.js quotes
   "lines": {"l1": {"text": "EN line", "aliases": [], "rate": 1.04, "fx": "rubberband=pitch=1.22"}},
   "starts": {"l1": 0.3}}          # optional; default = RU sentences.json starts in order
Steps:  python tools/en_mirror/mirror.py <slug> init|voice|assemble|sheet|build|all
Private audio stays in C:/M1lash/Работа/2d/<slug>_en; finals in C:/M1lash/Готово/2026-12-05_2d_en.
"""
import json, os, re, shutil, subprocess, sys, wave, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROJ = REPO / "2d-video" / "projects"
WORK = Path("C:/M1lash/Работа/2d")
DONE = Path("C:/M1lash/Готово/2026-12-05_2d_en")
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}


def sh(cmd, **kw):
    print("+", " ".join(map(str, cmd))[:200], flush=True)
    subprocess.run(list(map(str, cmd)), check=True, env=ENV, **kw)


def spec(slug):
    return json.loads((REPO / "tools/en_mirror/specs" / f"{slug}.json").read_text(encoding="utf-8"))


def init(s):
    src, dst = PROJ / s["slug"], PROJ / (s["slug"] + "_en")
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("build", "out", "*.bak"))
    (dst / "out").mkdir(exist_ok=True)
    left = []
    for js in list((dst / "scenes").rglob("*.js")):
        t = js.read_text(encoding="utf-8")
        for ru, en in sorted(s.get("strings", {}).items(), key=lambda kv: -len(kv[0])):
            if len(en) > 2 and en[0] == en[-1] == "'":  # an apostrophe inside a JS '...' literal breaks the scene
                en = "'" + en[1:-1].replace("'", "’") + "'"
            t = t.replace(ru, en)
        js.write_text(t, encoding="utf-8")
        for ln in t.splitlines():
            code = ln.split("//")[0]
            left += re.findall(r"'[^']*[А-Яа-яЁё][^']*'", code)
    c = json.loads((dst / "config.json").read_text(encoding="utf-8"))
    c.update(language="en", speechLanguage="en", title=s["title"])
    (dst / "config.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    print("INIT_OK", dst, "untranslated:", sorted(set(left)) or "none")


def voice(s):
    if not s.get("lines"):
        return print("no speech")
    VOICES = {"m1lash-voice-e-v1": "voice_e", "m1lash-voice-f-v1": "voice_f", "m1lash-voice-g-v1": "voice_g"}
    out = WORK / (s["slug"] + "_en") / "voice"
    shutil.rmtree(out, ignore_errors=True)
    denis = s.get("voice") == "denis"  # AGENTS §3 (05.12): new videos use studio voice E; "denis" only for old films voiced by Denis
    # two heroes (Denis 09.12): a line may name its own "voice_id"; each voice gets its own job and sub-folder
    groups = {}
    for k, v in s["lines"].items():
        vid = "denis-qwen3tts-reference-v1" if denis else v.get("voice_id", "m1lash-voice-e-v1")
        groups.setdefault(vid, []).append({"id": k, "text": v["text"], "rate": v.get("rate", 1.04), "asr_text_aliases": v.get("aliases", [])})
    merged = []
    for vid, utt in groups.items():
        spk = "denis" if denis else VOICES[vid]
        parts = [utt[i:i + 8] for i in range(0, len(utt), 8)]  # at most 8 lines per job
        for n, chunk in enumerate(parts):
            tag = ("" if len(groups) == 1 else f"_{spk}") + ("" if len(parts) == 1 else f"_p{n + 1}")
            job = {"job_id": s["slug"] + "_en" + tag, "language": "en", "utterances": chunk, "speaker": spk, "voice_id": vid}
            jp = REPO / "jobs/voice" / f"{s['slug']}_en{tag}.json"
            jp.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            sub = tag.lstrip("_").replace("_", "/")
            po = out / sub if sub else out
            if denis:
                sh([sys.executable, "scripts/pc/local_jobs.py", "voice", "--job", jp.relative_to(REPO), "--out", po], cwd=REPO)
            else:
                sh([sys.executable, "-I", "scripts/studio_voice_tts.py", "--job", jp.relative_to(REPO), "--out", po], cwd=REPO)
            for u in json.loads((po / "manifest.json").read_text(encoding="utf-8"))["utterances"]:
                if sub:
                    u["source_file"] = sub + "/" + u["source_file"]
                u.setdefault("speaker", spk)
                merged.append(u)
    (out / "manifest.json").write_text(json.dumps({"utterances": merged}, ensure_ascii=False, indent=1), encoding="utf-8")


def assemble(s):
    if not s.get("lines"):
        return print("no speech: keep RU voiceover track (music/sfx only)")
    import numpy as np
    from faster_whisper import WhisperModel
    P = PROJ / (s["slug"] + "_en"); V = WORK / (s["slug"] + "_en") / "voice"
    man = {u["id"]: u for u in json.loads((V / "manifest.json").read_text(encoding="utf-8"))["utterances"]}
    ru = json.loads((PROJ / s["slug"] / "timeline/sentences.json").read_text(encoding="utf-8"))
    ids = list(s["lines"])
    starts = s.get("starts") or {k: ru[i]["start"] for i, k in enumerate(ids)}
    SR = 24000; DUR = json.loads((P / "config.json").read_text(encoding="utf-8"))["duration"]
    m = WhisperModel("C:/M1lash/models/faster-whisper-small", device="cpu", compute_type="int8")
    norm = lambda x: re.sub(r"[^0-9a-z]", "", x.lower())
    retime = bool(s.get("retime"))  # EN longer than RU: stretch the film instead of failing
    RU_DUR = DUR
    out = np.zeros(int((DUR + (20 if retime else 0)) * SR), np.float32); words = []; sents = []; prev_end = 0
    for k in ids:
        fx = s["lines"][k].get("fx")
        cmd = ["ffmpeg", "-v", "error", "-i", str(V / man[k]["source_file"])] + (["-af", fx] if fx else []) + ["-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
        a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.int16).astype(np.float32)
        idx = np.where(np.abs(a) > 300)[0]; a = a[max(0, idx[0] - int(0.03 * SR)):idx[-1] + int(0.06 * SR)]
        t0 = max(float(starts[k]), prev_end + 0.15)
        end = t0 + len(a) / SR; prev_end = end
        flag = "  <-- shifted" if t0 > float(starts[k]) + 1e-6 else ""
        print(f"{k} start {t0:.2f} (ru {float(starts[k]):.2f}) end {end:.2f}{flag}")
        if end > DUR - 0.3 and not retime:
            raise SystemExit(f"NO-GO: {k} ends at {end:.2f} > duration {DUR}")
        i = int(t0 * SR); out[i:i + len(a)] += a
        tmp = os.path.join(tempfile.gettempdir(), f"enm_{s['slug']}_{k}.wav")
        w = wave.open(tmp, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.astype(np.int16).tobytes()); w.close()
        segs, _ = m.transcribe(tmp, language="en", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
        ww = [x for sg in segs for x in sg.words]; wl = [max(1, len(norm(x.word))) for x in ww]; tot = sum(wl); cx = []; ct = []; c = 0
        for x, l in zip(ww, wl):
            cx += [c / tot, (c + l) / tot]; ct += [x.start, x.end]; c += l
        text = s["lines"][k]["text"]; sw = text.split(); sl = [max(1, len(norm(x))) for x in sw]; T = sum(sl); c = 0; lw = []
        for x, l in zip(sw, sl):
            a0 = float(np.interp(c / T, cx, ct)); b0 = float(np.interp((c + l) / T, cx, ct)); c += l
            lw.append({"word": x, "start": round(t0 + a0, 3), "end": round(t0 + b0, 3), "speaker": man[k].get("speaker", "voice_e")})
        words += lw; sents.append({"id": k, "speaker": man[k].get("speaker", "voice_e"), "text": text, "start": lw[0]["start"], "end": lw[-1]["end"]})
    if retime:
        # piecewise-linear map RU time -> EN time, anchored on every line start/end; tail after the last line kept
        xs = [0.0]; ys = [0.0]
        for i, se in enumerate(sents):
            for a, b in ((ru[i]["start"], se["start"]), (ru[i]["end"], se["end"])):
                if a > xs[-1] and b > ys[-1]:
                    xs.append(float(a)); ys.append(float(b))
        DUR = round(max(RU_DUR, ys[-1] + (RU_DUR - xs[-1])), 2)
        xs.append(RU_DUR); ys.append(DUR)
        f = lambda t: round(float(np.interp(t, xs, ys)), 3)
        shp = P / "story/shots.json"; sj = json.loads(shp.read_text(encoding="utf-8"))
        for x in sj.get("shots", []) + sj.get("music", []):
            x["start"], x["end"] = f(x["start"]), f(x["end"])
        for x in sj.get("shots", []):
            for fx_ in x.get("sfx", []):
                pass  # sfx "at" is shot-relative
        sj["duration"] = DUR
        shp.write_text(json.dumps(sj, ensure_ascii=False, indent=1), encoding="utf-8")
        c = json.loads((P / "config.json").read_text(encoding="utf-8")); c["duration"] = DUR
        (P / "config.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
        out = out[:int(DUR * SR)]
        print(f"RETIMED shots to EN, duration {RU_DUR} -> {DUR}")
    o = np.clip(out, -32768, 32767).astype(np.int16)
    w = wave.open(str(P / "input/voiceover.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(o.tobytes()); w.close()
    (P / "timeline/words.json").write_text(json.dumps({"source": "whisper-word-timestamps", "words": words}, ensure_ascii=False, indent=1), encoding="utf-8")
    (P / "timeline/sentences.json").write_text(json.dumps(sents, ensure_ascii=False, indent=1), encoding="utf-8")
    (P / "input/script.txt").write_text("\n".join(s["lines"][k]["text"] for k in ids) + "\n", encoding="utf-8")
    print("ASSEMBLE_OK")


def sheet(s):
    sh(["node", "render.mjs", "--project", f"projects/{s['slug']}_en", "--sheet"], cwd=REPO / "2d-video")
    print("SHEET", PROJ / (s["slug"] + "_en") / "build/sheets/sheet_01.png")


def build(s):
    if b"obs64" in subprocess.run("tasklist", capture_output=True).stdout.lower():
        raise SystemExit("OBS records — no render")
    slug = s["slug"] + "_en"; P = PROJ / slug; W = WORK / slug; W.mkdir(parents=True, exist_ok=True); DONE.mkdir(parents=True, exist_ok=True)
    for js in (P / "scenes").rglob("*.js"):  # a broken scene renders as "MISSING SHOT"
        if subprocess.run(["node", "--check", str(js)], capture_output=True).returncode:
            raise SystemExit(f"NO-GO: syntax error in {js}")
    sh(["node", "render.mjs", "--project", f"projects/{slug}", "--workers", "6"], cwd=REPO / "2d-video")
    for hook in s.get("post_render", []):
        sh(hook, cwd=REPO / "2d-video")
    sh([sys.executable, "audio/mix.py", "--project", f"projects/{slug}"], cwd=REPO / "2d-video")
    raw = max((x for x in (P / "out").glob("*.mp4") if not x.stem.endswith("_up")), key=lambda x: x.stat().st_mtime)
    shutil.copy2(raw, W / "raw_before_loudness.mp4")
    sh([sys.executable, "skills/ext/ffmpeg-skill/scripts/loudness.py", W / "raw_before_loudness.mp4", "-I", "-14", "--overwrite", "-o", W / "loud.mp4"], cwd=REPO)
    up = P / "out" / f"{slug}_up.mp4"
    for crf, mr in (("22", 3600), ("24", 2600), ("26", 2000)):  # Chrome extension upload limit: < 10 MB
        sh(["ffmpeg", "-v", "error", "-y", "-i", W / "loud.mp4", "-c:v", "libx264", "-preset", "slow", "-crf", crf, "-maxrate", f"{mr}k", "-bufsize", f"{2 * mr}k",
            "-pix_fmt", "yuv420p", "-af", "volume=1.8dB,alimiter=limit=0.8:attack=2:release=60:level=false", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", up])
        if up.stat().st_size < 9.6e6:
            break
    r = subprocess.run([sys.executable, "skills/ext/ffmpeg-skill/scripts/check.py", str(up), "--platform", "youtube-shorts"], cwd=REPO, capture_output=True, text=True, env=ENV)
    print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if re.search(r"FAIL|loudness|peak|checks|duration", l)))
    sh([sys.executable, "skills/ext/ffmpeg-skill/scripts/look.py", up, "-o", W / "look.png", "--overwrite"], cwd=REPO, stdout=subprocess.DEVNULL)
    shutil.copy2(up, DONE / f"{slug}.mp4")
    print("BUILD_OK", up, round(up.stat().st_size / 1e6, 2), "MB; look:", W / "look.png")


if __name__ == "__main__":
    slug, step = sys.argv[1], sys.argv[2]
    s = spec(slug)
    for st in (["init", "voice", "assemble", "sheet"] if step == "all" else [step]):
        globals()[st](s)
