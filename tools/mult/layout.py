"""Lay a 2d-video cartoon out from its voice takes.
story/plan.json: {"voice_dir": "C:/M1lash/Работа/2d/<slug>/voice" | "voice_dirs": [dir_hero1, dir_hero2], "language": "ru", "lead": 0.05,
                  "shots": [{"id": "s01", "line": "l1", "tail": 0.3, "min": 2.0, "in": {...}, "sfx": [...], "amb": {...}},
                            {"id": "s02", "dur": 2.3, ...}, ...]}
A line shot lasts lead + speech + tail (at least "min"); a silent shot lasts "dur".
Writes input/voiceover.wav, timeline/words.json + sentences.json + mouth.json (lip-sync per speaker) (whisper words spread over the script text),
story/shots.json and config.json duration.  Usage: python -X utf8 tools/mult/layout.py 2d-video/projects/<slug>"""
import json, os, re, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np

P = Path(sys.argv[1]); plan = json.loads((P / "story/plan.json").read_text(encoding="utf-8"))
SR = 24000; lang = plan.get("language", "ru"); lead = plan.get("lead", 0.05)
# one voice ("voice_dir") or several heroes, each with its own voice ("voice_dirs": [dir, ...]; line ids must be unique)
man = {}
for vd in plan.get("voice_dirs") or [plan["voice_dir"]]:
    mf = json.loads((Path(vd) / "manifest.json").read_text(encoding="utf-8"))
    for u in mf["utterances"]:
        man[u["id"]] = {**u, "_dir": Path(vd), "speaker": u.get("speaker") or mf.get("speaker")}
from faster_whisper import WhisperModel
m = WhisperModel("C:/M1lash/models/faster-whisper-small", device="cpu", compute_type="int8")
norm = lambda x: re.sub(r"[^0-9a-zа-яё]", "", x.lower())
clips, t, shots, words, sents = [], 0.0, [], [], []
for sh in plan["shots"]:
    s = {k: v for k, v in sh.items() if k not in ("line", "tail", "min", "dur")}
    s.setdefault("in", {"type": "cut", "dur": 0.2}); s.setdefault("captions", True); s.setdefault("sfx", [])
    s["line"] = sh.get("line"); s["start"] = round(t, 3)
    if sh.get("line"):
        k = sh["line"]; u = man[k]
        a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(u["_dir"] / u["source_file"]), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                                         capture_output=True, check=True).stdout, dtype=np.int16).astype(np.float32)
        idx = np.where(np.abs(a) > 300)[0]; a = a[max(0, idx[0] - int(0.03 * SR)):idx[-1] + int(0.06 * SR)]
        t0 = t + (sh.get("lead", lead)); clips.append((t0, a, u["speaker"]))
        tmp = os.path.join(tempfile.gettempdir(), f"lay_{P.name}_{k}.wav")
        w = wave.open(tmp, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.astype(np.int16).tobytes()); w.close()
        segs, _ = m.transcribe(tmp, language=lang, word_timestamps=True, beam_size=5, condition_on_previous_text=False)
        ww = [x for sg in segs for x in sg.words]; wl = [max(1, len(norm(x.word))) for x in ww]; tot = sum(wl); cx, ct, c = [], [], 0
        for x, l in zip(ww, wl):
            cx += [c / tot, (c + l) / tot]; ct += [x.start, x.end]; c += l
        text = u["text"]; sw = text.split(); sl = [max(1, len(norm(x))) for x in sw]; T = sum(sl); c = 0; lw = []
        for x, l in zip(sw, sl):
            a0 = float(np.interp(c / T, cx, ct)); b0 = float(np.interp((c + l) / T, cx, ct)); c += l
            lw.append({"word": x, "start": round(t0 + a0, 3), "end": round(t0 + b0, 3), "speaker": u["speaker"]})
        words += lw; sents.append({"id": k, "speaker": u["speaker"], "text": text, "start": lw[0]["start"], "end": lw[-1]["end"]})
        d = max(sh.get("min", 0), (t0 - t) + len(a) / SR + sh.get("tail", 0.3))
        print(f"{sh['id']} {k}: {t:.2f}-{t + d:.2f} speech {len(a) / SR:.2f}s  «{text}»  asr={' '.join(x.word for x in ww)}")
    else:
        d = sh["dur"]; print(f"{sh['id']} silent: {t:.2f}-{t + d:.2f}")
    t += d; s["end"] = round(t, 3); shots.append(s)
DUR = round(t, 2); out = np.zeros(int(DUR * SR) + SR, np.float32)
for t0, a, _ in clips:
    i = int(t0 * SR); out[i:i + len(a)] += a
# lip-sync: per-speaker mouth opening 0..1 at 30 fps from the take's loudness (fast open, slower close, 95th pct = fully open)
FPS = 30; nf = int(DUR * FPS) + 2; tracks = {}
for t0, a, spk in clips:
    hop = SR // FPS; n = len(a) // hop
    if n < 2: continue
    rms = np.sqrt(np.mean((a[:n * hop].reshape(n, hop) / 32768.0) ** 2, axis=1))
    tr = tracks.setdefault(spk, {"env": np.zeros(nf, np.float32), "ref": []}); f0 = int(round(t0 * FPS))
    seg = tr["env"][f0:f0 + n]; tr["env"][f0:f0 + len(seg)] = np.maximum(seg, rms[:len(seg)]); tr["ref"].append(rms)
mouth = {}
for spk, tr in tracks.items():
    ref = float(np.percentile(np.concatenate(tr["ref"]), 95)) or 1.0; gate = ref * 0.12
    x = np.clip((tr["env"] - gate) / (ref - gate), 0, 1); y = np.zeros_like(x); v = 0.0
    for i, xi in enumerate(x):
        v = v + (xi - v) * (0.75 if xi > v else 0.35); y[i] = v
    mouth[spk] = [round(float(q), 2) for q in y]
(P / "timeline/mouth.json").write_text(json.dumps({"fps": FPS, "tracks": mouth}), encoding="utf-8")
o = np.clip(out[:int(DUR * SR)], -32768, 32767).astype(np.int16)
w = wave.open(str(P / "input/voiceover.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(o.tobytes()); w.close()
(P / "timeline/words.json").write_text(json.dumps({"source": "whisper-word-timestamps", "words": words}, ensure_ascii=False, indent=1), encoding="utf-8")
(P / "timeline/sentences.json").write_text(json.dumps(sents, ensure_ascii=False, indent=1), encoding="utf-8")
sj = {"title": P.name, "duration": DUR, "music": [{"start": 0, "end": DUR, "mood": plan.get("mood", "playful"), "intensity": plan.get("intensity", 0.45)}], "sfx": [], "shots": shots}
(P / "story/shots.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1), encoding="utf-8")
c = json.loads((P / "config.json").read_text(encoding="utf-8")); c["duration"] = DUR
(P / "config.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
print("LAYOUT_OK duration", DUR)
