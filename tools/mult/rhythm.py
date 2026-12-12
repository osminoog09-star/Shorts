"""Rhythm gate for 2d-video cartoons (rules from reports/audit/2026-12-12_2d_engine_audit.md, skill m1lash-studio §2к).
check(project_dir) -> list of "WARN …" strings; empty list = PASS. Used by layout.py (before render) and build.py.
Usage: python -X utf8 tools/mult/rhythm.py 2d-video/projects/<slug>"""
import json, sys
from pathlib import Path

EVENT_SFX = {"impact", "hit", "stinger", "whoosh", "swish", "pop", "ding", "riser", "phonering", "phonebuzz", "blip", "counter"}


def check(P):
    P = Path(P); warn = []
    shots = json.loads((P / "story/shots.json").read_text(encoding="utf-8"))["shots"]
    wj = json.loads((P / "timeline/words.json").read_text(encoding="utf-8")); words = wj["words"] if isinstance(wj, dict) else wj
    L = [s["end"] - s["start"] for s in shots]; mean = sum(L) / len(L)
    if mean > 2.2: warn.append(f"WARN rhythm: mean shot {mean:.2f}s > 2.2s (cut more often or split long shots)")
    for s, l in zip(shots, L):
        if l > 3.5: warn.append(f"WARN rhythm: {s['id']} lasts {l:.2f}s > 3.5s (punch-in or a new beat inside)")
    sfx = [(s["start"] + x.get("at", 0), x.get("name")) for s in shots for x in s.get("sfx", [])]
    if words and words[0]["start"] > 0.5 and not any(t <= 0.3 for t, n in sfx):
        warn.append(f"WARN hook: first word at {words[0]['start']:.2f}s and no sound event in 0–0.3s")
    cuts = [s["start"] for s in shots[1:]]
    if not any(3.0 <= t <= 5.0 for t in cuts + [t for t, n in sfx if n in EVENT_SFX]):
        warn.append("WARN beat2: no cut or event sfx in 3–5s (main drop-off is at 4–6s: put the second surprise there)")
    for a, b in zip(words, words[1:]):
        g0, g1 = a["end"], b["start"]
        if g1 - g0 > 1.5 and not any(g0 <= t <= g1 for t, n in sfx) and not any(g0 < c < g1 for c in cuts):
            warn.append(f"WARN gap: {g1 - g0:.1f}s without speech, cut or sfx at {g0:.1f}–{g1:.1f}s")
    code = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in (P / "scenes/shots").glob("*.js"))
    if "/lib/mult.js" not in code and "talk:" not in code:
        warn.append("WARN lipsync: shots draw heroes without the kit/talk — mouths will not move with the voice")
    if "/lib/mult.js" in code and not (P / "timeline/mouth.json").exists():
        warn.append("WARN lipsync: timeline/mouth.json missing — run tools/mult/layout.py")
    return warn


if __name__ == "__main__":
    w = check(sys.argv[1]); print("\n".join(w) if w else "RHYTHM_PASS")
