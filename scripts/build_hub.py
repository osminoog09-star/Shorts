#!/usr/bin/env python3
"""Хаб студии M1lash (только чтение): собирает site/studio/hub.json из файлов репо.

Источники:
- reports/youtube/latest.json — YouTube Data/Analytics API (ежедневно, youtube-analytics.yml)
- reports/youtube/ypp.json — темп к монетизации
- reports/research/data/*_channel_stats.tsv — снимки из YouTube Studio (удержание, «продолжили смотреть»)
- publishing/receipts/*.json, publishing/queue/*.json — заливки, даты, описания
- publishing/hub/production.json — как сделан ролик (tools/hub/collect_production.py на ПК)
- publishing/hub/overrides.json — ручные описания рубрик и роликов
- reports/research/*_channel_audit.md, reports/learnings.md — анализ и уроки
- site/studio/content/*.md — технологии, словарь метрик
Запуск: python3 scripts/build_hub.py (motion-pages.yml перед деплоем).
"""
import datetime as dt
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "studio" / "hub.json"


def jload(rel, default=None):
    try:
        return json.loads((ROOT / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def text(rel):
    try:
        return (ROOT / rel).read_text(encoding="utf-8")
    except OSError:
        return ""


def seconds(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def num(x):
    try:
        return float(str(x).replace(",", ".").replace(" ", "").replace(" ", ""))
    except (TypeError, ValueError):
        return None


def med(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return round(statistics.median(vals), 1) if vals else None


def studio_snapshot():
    files = sorted((ROOT / "reports" / "research" / "data").glob("*_channel_stats.tsv"))
    if not files:
        return {}, None
    f = files[-1]
    lines = f.read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    out = {}
    for ln in lines[1:]:
        p = ln.split("\t")
        row = dict(zip(head, p + [""] * (len(head) - len(p))))
        out[row["id"]] = {
            "stayed_pct": num(row.get("stayed_pct")),
            "ctr_pct": num(row.get("ctr_pct")),
            "impressions": num(row.get("impr")),
            "studio_views": num(row.get("views")),
            "studio_avg_pct": num(row.get("avg_pct")),
            "ret_3s": num(row.get("ret_3s")),
            "ret_mid": num(row.get("ret_mid")),
            "ret_end": num(row.get("ret_end")),
        }
    return out, f.name[:10]


def receipts():
    by_id = {}
    for f in sorted((ROOT / "publishing" / "receipts").glob("*.json")):
        r = jload(f.relative_to(ROOT), {}) or {}
        if isinstance(r, list):  # lab receipts hold several uploads (RU/EN, re-uploads): take the latest dict
            r = next((x for x in reversed(r) if isinstance(x, dict)), {})
        vid = r.get("youtube_id") or r.get("video_id")
        if not vid:
            continue
        man = jload(r.get("manifest"), {}) if r.get("manifest") else {}
        md = (man or {}).get("metadata") or {}
        pub = r.get("publish_at") or r.get("publish_at_utc")
        by_id[vid] = {
            "receipt": f.name,
            "publish_at": pub,
            "playlist": r.get("playlist"),
            "description": md.get("description"),
            "tags": md.get("tags"),
            "voice": r.get("voice"),
            "ai_disclosure": r.get("ai_disclosure"),
        }
    return by_id


def rubric(title, dur, prod):
    t = (title or "").lower()
    if prod and "inzh" in (prod.get("receipt") or ""):
        return "Инженерные парадоксы"
    if prod:
        return "Мультики M1lash"
    if dur and dur > 180:
        return "Игровые серии"
    if "#activematter" in t:
        return "Игры: Active Matter"
    if "#wardogs" in t:
        return "Игры: Wardogs"
    return "Другое"


def md_section(md, name):
    m = re.search(r"^## " + re.escape(name) + r"[^\n]*\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    return m.group(1).strip() if m else ""


def main():
    now = dt.datetime.now(dt.timezone.utc)
    latest = jload("reports/youtube/latest.json", {}) or {}
    ypp = jload("reports/youtube/ypp.json", {}) or {}
    prod = jload("publishing/hub/production.json", {}) or {}
    over = jload("publishing/hub/overrides.json", {}) or {}
    snap, snap_date = studio_snapshot()
    rec = receipts()
    an = latest.get("videos") or {}
    traffic = ((latest.get("traffic") or {}).get("videos")) or {}

    videos = []
    for v in latest.get("inventory") or []:
        vid = v["video_id"]
        st = v.get("statistics") or {}
        dur = seconds(v.get("duration"))
        p = prod.get(vid)
        m = an.get(vid) or {}
        r = rec.get(vid, {})
        tr = {t["insightTrafficSourceType"]: t["views"] for t in traffic.get(vid) or [] if t.get("views")}
        o = (over.get("videos") or {}).get(vid, {})
        item = {
            "id": vid,
            "title": v.get("title"),
            "published_at": v.get("published_at"),
            "publish_at": r.get("publish_at"),
            "privacy": v.get("privacy"),
            "duration_s": dur,
            "kind": "long" if dur and dur > 180 else "short",
            "rubric": o.get("rubric") or rubric(v.get("title"), dur, p),
            "views": int(st.get("viewCount", 0) or 0),
            "likes": int(st.get("likeCount", 0) or 0),
            "comments": int(st.get("commentCount", 0) or 0),
            "an": {
                "window": [latest.get("start"), latest.get("end")],
                "engaged_views": m.get("engagedViews"),
                "avg_view_pct": round(m["averageViewPercentage"], 1) if m.get("averageViewPercentage") is not None else None,
                "avg_view_s": m.get("averageViewDuration"),
                "subs": m.get("subscribersGained"),
                "shares": m.get("shares"),
                "minutes": m.get("estimatedMinutesWatched"),
            },
            "traffic": tr,
            "studio": snap.get(vid),
            "production": p,
            "description": r.get("description"),
            "tags": r.get("tags"),
            "note": o.get("note"),
        }
        s = item["studio"] or {}
        item["stayed_pct"] = s.get("stayed_pct")
        item["avg_pct"] = s.get("studio_avg_pct") if s.get("studio_avg_pct") is not None else item["an"]["avg_view_pct"]
        videos.append(item)
    videos.sort(key=lambda x: x.get("published_at") or "", reverse=True)

    # рубрики: опубликованные Shorts
    rubrics = {}
    for v in videos:
        if v["privacy"] != "public":
            continue
        rubrics.setdefault(v["rubric"], []).append(v)
    rsum = []
    for name, vs in rubrics.items():
        rsum.append({
            "name": name,
            "count": len(vs),
            "views_total": sum(x["views"] for x in vs),
            "views_median": med([x["views"] for x in vs]),
            "avg_view_pct_median": med([x["avg_pct"] for x in vs]),
            "stayed_median": med([(x.get("studio") or {}).get("stayed_pct") for x in vs]),
            "like_rate_pct": round(100 * sum(x["likes"] for x in vs) / max(1, sum(x["views"] for x in vs)), 2),
            "about": (over.get("rubrics") or {}).get(name),
        })
    rsum.sort(key=lambda r: -(r["views_median"] or 0))

    upcoming = []
    for vid, r in rec.items():
        pa = r.get("publish_at")
        if not pa:
            continue
        try:
            t = dt.datetime.fromisoformat(pa.replace("Z", "+00:00"))
        except ValueError:
            continue
        if t > now:
            title = next((v["title"] for v in videos if v["id"] == vid), None)
            upcoming.append({"id": vid, "publish_at": t.isoformat(), "title": title, "playlist": r.get("playlist")})
    upcoming.sort(key=lambda x: x["publish_at"])

    cs = latest.get("channel_statistics") or {}
    pace = ypp.get("pace") or {}
    audits = sorted((ROOT / "reports" / "research").glob("*_channel_audit.md"))
    learn = text("reports/learnings.md")
    hub = {
        "generated_at": now.isoformat(),
        "api_fetched_at": latest.get("fetched_at"),
        "studio_snapshot": snap_date,
        "channel": {
            "subscribers": int(cs.get("subscriberCount", 0) or 0),
            "views_current_videos": int(cs.get("viewCount", 0) or 0),
            "video_count": int(cs.get("videoCount", 0) or 0),
            "views_lifetime_studio": (over.get("channel") or {}).get("views_lifetime_studio"),
            "facts": (over.get("channel") or {}).get("facts", []),
        },
        "daily_views": latest.get("recent_daily_views") or [],
        "ypp": {
            "subs_per_day": pace.get("subs_per_day"),
            "shorts_views_per_day": pace.get("shorts_views_per_day"),
            "need_subs": 1000,
            "need_shorts_views_90d": 10_000_000,
            "shorts_views_90d": sum(d.get("views", 0) for d in (ypp.get("shorts_daily_90") or [])),
        },
        "rubrics": rsum,
        "videos": videos,
        "upcoming": upcoming,
        "analysis_md": audits[-1].read_text(encoding="utf-8") if audits else "",
        "analysis_file": audits[-1].name if audits else None,
        "learnings": {
            "works": md_section(learn, "Работает"),
            "fails": md_section(learn, "Не работает"),
            "hypotheses": md_section(learn, "Гипотезы на проверку"),
        },
        "tech_md": text("site/studio/content/tech.md"),
        "guide_md": text("site/studio/content/guide.md"),
        "rules_md": text("site/studio/content/rules.md"),
    }
    OUT.write_text(json.dumps(hub, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"hub.json: {len(videos)} videos, {len(rsum)} rubrics, {len(upcoming)} upcoming")


if __name__ == "__main__":
    main()
