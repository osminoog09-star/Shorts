#!/usr/bin/env python3
"""Собирает «как сделан ролик» для хаба студии из локальных проектов 2d-video (не в git).

Запускать на ПК после нового мультика: python tools/hub/collect_production.py
Выход: publishing/hub/production.json (в git, без приватных файлов и путей ПК).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJ = ROOT / "2d-video" / "projects"
OUT = ROOT / "publishing" / "hub" / "production.json"


def jload(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def clean(s):
    s = re.sub(r"[A-Za-z]:[/\\][^ ,;)]*", "", s or "")
    return re.sub(r"\s{2,}", " ", s).strip(" ,;()")


def bible_info(text):
    info = {}
    m = re.search(r"\*\*Логлайн:\*\*\s*(.+)", text)
    if m:
        info["logline"] = m.group(1).strip()
    m = re.search(r"\*\*Почему эта тема:\*\*\s*(.+)", text)
    if m:
        info["why"] = m.group(1).strip()
    m = re.search(r"\*\*Музыка:\*\*\s*(.+)", text)
    if m:
        info["music_plan"] = m.group(1).strip()
    if "logline" not in info:
        lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
        if lines:
            info["logline"] = re.sub(r"\*\*", "", lines[0])[:400]
    return info


def project(slug):
    d = PROJ / slug
    if not d.exists():
        return None
    cfg = jload(d / "config.json", {}) or {}
    shots = jload(d / "story" / "shots.json", {}) or {}
    sl = shots.get("shots", []) if isinstance(shots, dict) else shots
    sents = jload(d / "timeline" / "sentences.json", []) or []
    bible = (d / "story" / "bible.md")
    binfo = bible_info(bible.read_text(encoding="utf-8")) if bible.exists() else {}
    sets = sorted({s.get("set") for s in sl if s.get("set")})
    sfx = sum(len(s.get("sfx") or []) for s in sl)
    hybrid = (d / "assets").exists() and any((d / "assets").glob("*.png"))
    first = sl[0] if sl else {}
    return {
        "project": slug,
        "duration_s": round(float(shots.get("duration") or cfg.get("duration") or 0), 1) if isinstance(shots, dict) else cfg.get("duration"),
        "fps": cfg.get("fps"),
        "aspect": cfg.get("aspect"),
        "style": "гибрид: фоны SDXL + люди кодом" if hybrid else f"2D-код ({cfg.get('style') or 'flat'})",
        "shots": len(sl),
        "avg_shot_s": round((float(shots.get("duration") or 0) / len(sl)), 2) if sl and isinstance(shots, dict) and shots.get("duration") else None,
        "sets": sets,
        "sfx_cues": sfx,
        "captions": cfg.get("captions", True),
        "music": bool((cfg.get("music") or {}).get("enabled")),
        "first_shot": {"line": first.get("line"), "scene": first.get("scene"), "end": first.get("end")},
        "script": [{"t": round(s.get("start", 0), 2), "text": s.get("text")} for s in sents][:40],
        **binfo,
    }


def main():
    out = {}
    for f in sorted((ROOT / "publishing" / "receipts").glob("*.json")):
        r = jload(f, {}) or {}
        if isinstance(r, list):  # лабы: RU+EN в одном файле, берём последний объект
            r = next((x for x in reversed(r) if isinstance(x, dict)), {})
        src = r.get("source") or ""
        m = re.search(r"2d-video/projects/([a-z_0-9]+)", src)
        vid = r.get("youtube_id")
        if not (m and vid):
            continue
        p = project(m.group(1)) or {"project": m.group(1)}
        p.update({
            "receipt": f.name,
            "voice": clean(r.get("voice", "")),
            "source_note": clean(src),
            "hook_rules": r.get("hook_rules"),
            "thumbnail": r.get("thumbnail"),
            "playlist": r.get("playlist"),
        })
        out[vid] = p
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out)} videos -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
