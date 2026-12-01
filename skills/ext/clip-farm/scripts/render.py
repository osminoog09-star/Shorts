"""Station 5: picks.json -> 9:16 clips. python render.py video.mp4 words.json picks.json style.json out_dir
pick:  {"id": "01", "start": 120.5, "end": 148.0, "hook": [141.0, 143.4] or null, "title": "…", "caption": "…", "hashtags": ["#x"], "scenes": [{"from": 130.2, "layout": "full"}] or null}
"scenes" changes the layout when the streamer switches the camera; each entry may override layout, face, screen.
style: {"layout": "split"|"full", "face": [x,y,w,h], "screen": [x,y,w,h], "top": 0.4, "accent": "#4BE58F", "font": "Arial", "max_gap": 0.5, "chunk": 3, "fixes": {"heard": "right"}}
Boxes are shares of the frame (0-1); the agent sets them by looking at a frame."""
import json, subprocess, sys
from pathlib import Path

W, H = 1080, 1920


def run(cmd): subprocess.run(cmd, check=True)


def ass_time(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass_color(hex_):
    return f"&H00{hex_[5:7]}{hex_[3:5]}{hex_[1:3]}&"


def keep_ranges(words, start, end, gap):
    """Speech ranges with silences over `gap` cut out; 0.12 s of air stays on both sides."""
    ws = [w for w in words if w["s"] >= start - 0.05 and w["e"] <= end + 0.05]
    if not ws: return [[start, end]]
    out = [[max(start, ws[0]["s"] - 0.12), ws[0]["e"]]]
    for a, b in zip(ws, ws[1:]):
        if b["s"] - a["e"] > gap:
            out[-1][1] = a["e"] + 0.12
            out.append([b["s"] - 0.12, b["e"]])
        else: out[-1][1] = b["e"]
    out[-1][1] = min(end, out[-1][1] + 0.35)
    return out


def subtitles(path, words, ranges, title, style, seams):
    hi, font, n = ass_color(style.get("accent", "#4BE58F")), style.get("font", "Arial"), style.get("chunk", 3)
    head = f"""[Script Info]
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV
Style: W,{font},96,&H00FFFFFF,&H00000000,&H64000000,-1,1,7,2,5,90,90,0
Style: T,{font},58,&H00111111,&H00FFFFFF,&H00FFFFFF,-1,3,18,0,5,120,120,0

[Events]
Format: Layer,Start,End,Style,Text
"""
    ev, at = [], 0
    for (a, b), seam in zip(ranges, seams):  # the title sits on the seam, or near the top when the face fills the frame
        ev.append(f"Dialogue: 1,{ass_time(at)},{ass_time(at + b - a)},T,{{\\pos({W // 2},{seam})}}{title}")
        at += b - a
    off = 0
    for a, b in ranges:
        ws = [w for w in words if a - 0.05 <= w["s"] < b]
        for i in range(0, len(ws), n):
            grp = ws[i:i + n]
            for k, w in enumerate(grp):
                s = off + max(0, w["s"] - a)
                e = off + min(b - a, (grp[k + 1]["s"] if k + 1 < len(grp) else (ws[i + n]["s"] if i + n < len(ws) else b)) - a)
                txt = " ".join((f"{{\\c{hi}}}{g['w'].upper()}{{\\c&H00FFFFFF&}}" if j == k else g["w"].upper()) for j, g in enumerate(grp))
                ev.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},W,{{\\pos({W // 2},{int(H * 0.69)})}}{txt}")
        off += b - a
    path.write_text(head + "\n".join(ev), encoding="utf-8")


def crop(box): return f"crop=trunc(iw*{box[2]}/2)*2:trunc(ih*{box[3]}/2)*2:iw*{box[0]}:ih*{box[1]}"


def fill(w, h): return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"


def main(video, words_f, picks_f, style_f, out_d):
    words = json.loads(Path(words_f).read_text(encoding="utf-8"))
    base = json.loads(Path(style_f).read_text(encoding="utf-8"))
    fixes = {k.lower(): v for k, v in base.get("fixes", {}).items()}  # words Whisper misheard
    for w in words:
        core = w["w"].strip(".,!?").lower()
        if core in fixes: w["w"] = w["w"].lower().replace(core, fixes[core])
    for k in range(len(words) - 1, 0, -1):  # Whisper splits "0.3" into "0" and ".3"
        if words[k]["w"].strip()[:1] == "." and words[k]["w"].strip()[1:2].isdigit():
            words[k - 1] = {**words[k - 1], "w": words[k - 1]["w"] + words[k]["w"].strip(), "e": words[k]["e"]}; del words[k]
    for p in json.loads(Path(picks_f).read_text(encoding="utf-8")):
        style = {**base, **p.get("style", {})}
        d = Path(out_d) / p["id"]; d.mkdir(parents=True, exist_ok=True)
        ranges = keep_ranges(words, p["start"], p["end"], style.get("max_gap", 0.5))
        if p.get("hook"): ranges = [p["hook"]] + ranges
        top = int(H * style.get("top", 0.4) / 2) * 2
        t0 = min(a for a, _ in ranges) - 1
        cuts = sorted(x["from"] for x in p.get("scenes") or [])
        pieces = []
        for a, b in ranges:
            inner = [a] + [c for c in cuts if a + 0.05 < c < b - 0.05] + [b]
            pieces += list(zip(inner, inner[1:]))
        ranges = pieces
        seams = []
        for a, _ in ranges:
            lay = style["layout"]
            for x in sorted(p.get("scenes") or [], key=lambda x: x["from"]):
                if x["from"] <= a + 0.05: lay = x.get("layout", lay)
            seams.append(top if lay == "split" else 230)
        subtitles(d / "subs.ass", words, ranges, p["title"], style, seams)
        f = []
        for i, (a, b) in enumerate(ranges):
            sc = dict(style)
            for x in sorted(p.get("scenes") or [], key=lambda x: x["from"]):
                if x["from"] <= a + 0.05: sc.update({k: v for k, v in x.items() if k != "from"})
            head = f"[0:v]trim={a - t0:.3f}:{b - t0:.3f},setpts=PTS-STARTPTS,fps=30"
            if sc["layout"] == "split":
                f.append(f"{head},split[x{i}][y{i}];[x{i}]{crop(sc['face'])},{fill(W, top)}[f{i}];[y{i}]{crop(sc['screen'])},{fill(W, H - top)}[s{i}];[f{i}][s{i}]vstack,setsar=1[v{i}]")
            else:
                f.append(f"{head},{crop(sc.get('full') or sc['face'])},{fill(W, H)}[v{i}]")
            f.append(f"[0:a]atrim={a - t0:.3f}:{b - t0:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0, b - a - 0.02):.3f}:d=0.02[a{i}]")
        f.append("".join(f"[v{i}][a{i}]" for i in range(len(ranges))) + f"concat=n={len(ranges)}:v=1:a=1[v][a]")
        f.append("[v]ass=subs.ass[o];[a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t0):.3f}", "-t", f"{max(b for _, b in ranges) - t0 + 1:.3f}", "-i", str(Path(video).resolve()), "-filter_complex", ";".join(f), "-map", "[o]", "-map", "[ao]",
                        "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "video.mp4"], check=True, cwd=d)
        (d / "caption.txt").write_text(p["caption"] + "\n" + " ".join(p["hashtags"]), encoding="utf-8")
        (d / "pick.json").write_text(json.dumps({**p, "ranges": ranges}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("ok", p["id"], round(sum(b - a for a, b in ranges), 1), "s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
