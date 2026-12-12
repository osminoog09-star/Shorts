"""Render + mix + loudness + <10 MB upload copy + check/look for any 2d-video project (RU originals; EN mirrors use en_mirror build).
Usage: python -X utf8 tools/mult/build.py <slug> [--draft]   (--draft: test build, nothing goes to Готово)"""

import json, os, re, shutil, subprocess, sys, wave, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROJ = REPO / "2d-video" / "projects"
WORK = Path("C:/M1lash/Работа/2d")
import datetime
DONE = Path("C:/M1lash/Готово") / f"{datetime.date.today():%Y-%m-%d}_2d"
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}




def sh(cmd, **kw):
    print("+", " ".join(map(str, cmd))[:200], flush=True)
    subprocess.run(list(map(str, cmd)), check=True, env=ENV, **kw)


def build(slug, draft=False):
    if b"obs64" in subprocess.run("tasklist", capture_output=True).stdout.lower():
        raise SystemExit("OBS records — no render")
    P = PROJ / slug; W = WORK / slug; W.mkdir(parents=True, exist_ok=True); DONE.mkdir(parents=True, exist_ok=True)
    for js in (P / "scenes").rglob("*.js"):  # a broken scene renders as "MISSING SHOT"
        if subprocess.run(["node", "--check", str(js)], capture_output=True).returncode:
            raise SystemExit(f"NO-GO: syntax error in {js}")
    sys.path.insert(0, str(Path(__file__).resolve().parent)); from rhythm import check
    rw = check(P); print("\n".join(rw) if rw else "RHYTHM_PASS")
    sh(["node", "render.mjs", "--project", f"projects/{slug}", "--workers", "6"], cwd=REPO / "2d-video")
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
    if not draft: shutil.copy2(up, DONE / f"{slug}.mp4")
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "audit.py"), slug], env=ENV)
    print("BUILD_OK" + (" (draft, not copied to Готово)" if draft else "") + (f" with {len(rw)} WARN" if rw else ""), up, round(up.stat().st_size / 1e6, 2), "MB; look:", W / "look.png")



if __name__ == "__main__":
    build(sys.argv[1], draft="--draft" in sys.argv)
