"""Objective audit of 2d-video cartoons: picture rhythm, speech, static frames, hook/question, lip-sync, kit use, + channel numbers.
Usage: python -X utf8 tools/mult/audit.py [slug ...]   (default: every RU project with a final MP4)
Writes reports/audit/2d_engine_metrics.json and prints a table. Metrics are signals, not a verdict: watch the look sheets too."""
import csv, glob, json, re, subprocess, sys
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parents[2]; PROJ = REPO / "2d-video/projects"


def frames(mp4, fps=4, w=90, h=160):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def stats_by_id():
    rows = {}
    for r in csv.DictReader(open(REPO / "reports/videos.csv", encoding="utf-8")):
        if r["video_id"]: rows[r["video_id"]] = {**rows.get(r["video_id"], {}), **{k: v for k, v in r.items() if v}}
    return rows


def slug_ids():
    out = {}
    for f in glob.glob(str(REPO / "publishing/receipts/mult_*.json")):
        d = json.load(open(f, encoding="utf-8")); m = re.search(r"projects/([a-z_0-9]+)", d.get("source", ""))
        s = m.group(1) if m else re.sub(r"_\d{8}$", "", Path(f).stem[5:])
        out[s] = d.get("youtube_id")
    return out


def audit(slug, st, vid):
    P = PROJ / slug
    mp4s = [x for x in (P / "out").glob("*.mp4") if not x.stem.endswith("_up")] or list((P / "out").glob("*.mp4"))
    if not mp4s: return None
    mp4 = max(mp4s, key=lambda x: x.stat().st_mtime)
    shots = json.load(open(P / "story/shots.json", encoding="utf-8"))["shots"]
    wj = json.load(open(P / "timeline/words.json", encoding="utf-8")); words = wj["words"] if isinstance(wj, dict) else wj
    dur = shots[-1]["end"]; L = [s["end"] - s["start"] for s in shots]
    gaps = [b["start"] - a["end"] for a, b in zip(words, words[1:])]
    code = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in (P / "scenes/shots").glob("*.js"))
    plan = json.load(open(P / "story/plan.json", encoding="utf-8")) if (P / "story/plan.json").exists() else {}
    F = frames(mp4); d = np.abs(np.diff(F, axis=0)).mean(axis=(1, 2)); still = d < 1.2
    run = best = 0
    for x in still: run = run + 1 if x else 0; best = max(best, run)
    speakers = sorted({w.get("speaker", "?") for w in words})
    r = {"slug": slug, "video_id": vid, "dur": round(dur, 1), "shots": len(shots), "shot_mean": round(float(np.mean(L)), 2), "shot_max": round(max(L), 2),
         "shots_over_5s": sum(x > 5 for x in L), "first_word": round(words[0]["start"], 2) if words else None,
         "max_gap": round(max(gaps), 2) if gaps else 0, "gaps_over_1_5": sum(g > 1.5 for g in gaps),
         "speech_share": round(sum(w["end"] - w["start"] for w in words) / dur, 2), "speakers": len(speakers),
         "static_share": round(float(still.mean()), 2), "static_run_s": round(best / 4, 2), "motion": round(float(d.mean()), 2),
         "hook": bool(re.search(r"HOOK\s*=|hook", code)) or bool(plan.get("hook")), "question": bool(re.search(r"QUESTION\s*=", code)) or bool(plan.get("question")),
         "lipsync": "talk:" in code or "/lib/mult.js" in code, "kit": "/lib/mult.js" in code, "loc": code.count("\n"),
         "plates": len(list((P / "assets").glob("plate_*.png"))), "silent_shots": sum(1 for s in shots if not s.get("line"))}
    s = st.get(vid or "", {})
    for k in ("yt_views", "yt_engagedViews", "yt_averageViewPercentage", "yt_likes", "yt_comments", "yt_subscribersGained", "date"):
        r[k] = s.get(k)
    if r["yt_views"] and r["yt_engagedViews"]:
        r["stayed"] = round(float(r["yt_engagedViews"]) / float(r["yt_views"]), 3)
    return r


if __name__ == "__main__":
    st, ids = stats_by_id(), slug_ids()
    slugs = sys.argv[1:] or sorted(p.name for p in PROJ.iterdir() if p.is_dir() and not p.name.endswith("_en") and (p / "story/shots.json").exists()
                                   and (p / "timeline/words.json").exists() and p.name not in ("styletest", "thumbs", "hero_lab"))
    res = [r for r in (audit(s, st, ids.get(s)) for s in slugs) if r]
    out = REPO / "reports/audit/2d_engine_metrics.json"; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    cols = ["slug", "dur", "shots", "shot_mean", "shot_max", "first_word", "max_gap", "static_share", "static_run_s", "lipsync", "kit", "yt_views", "stayed", "yt_averageViewPercentage"]
    print(" | ".join(cols))
    for r in res: print(" | ".join(str(r.get(c)) for c in cols))
    print("wrote", out)
