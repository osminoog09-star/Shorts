#!/usr/bin/env python3
"""Собирает данные для сайта «Студия M1lash» (site/studio/) из файлов репо.

Источники: reports/youtube/latest.json (Codex, аналитика), publishing/queue.json и
publishing/receipts/*.json (паспорта и заливки), publishing/playlists.json, reports/learnings.md,
reports/weekly/*.md. Сетка слотов — AGENTS.md, раздел 5 (дублируется тут, менять вместе).
Выход: site/studio/data.json. Запускается в motion-pages.yml перед деплоем GitHub Pages.
"""
import datetime as dt
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo
from clip_lifecycle import resolve as film_lifecycle, classify_requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "studio" / "data.json"
TZ = ZoneInfo("Europe/Tallinn")

# AGENTS.md §5 (решение 04.11) — 2 Shorts ежедневно + 2 оригинальных мультфильма в неделю.
GRID = {
    0: [("10:00", "Кино-Shorts"), ("20:00", "Оригинальный юмористический скетч")],
    1: [("10:00", "Кино-Shorts"), ("20:00", "Оригинальный юмористический скетч")],
    2: [("10:00", "Кино-Shorts"), ("15:00", "Мультфильм — по готовности"), ("20:00", "Оригинальный юмористический скетч")],
    3: [("10:00", "Кино-Shorts"), ("20:00", "Оригинальный юмористический скетч")],
    4: [("10:00", "Кино-Shorts"), ("20:00", "Оригинальный юмористический скетч")],
    5: [("10:00", "Кино-Shorts"), ("15:00", "Рисованный мультфильм (обязательно)"), ("20:00", "Оригинальный юмористический скетч")],
    6: [("10:00", "Кино-Shorts"), ("20:00", "Оригинальный юмористический скетч")],
}

def load(path, default=None):
    p = ROOT / path
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def normalize_receipt(value):
    """Match the Studio's existing last-object policy for RU/EN lab receipts."""
    if isinstance(value, dict):
        return value
    if isinstance(value, list):
        return next((entry for entry in reversed(value) if isinstance(entry, dict)), {})
    raise ValueError(f"Unsupported receipt JSON type: {type(value).__name__}")


def seconds(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def section(md, name):
    m = re.search(r"^## " + name + r"\s*\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    if not m:
        return []
    items = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if line.startswith("- "):
            items.append(line[2:].strip())
    return [i for i in items if not i.startswith("_(")]


def owner_left_deleted(manifest):
    decision = (manifest or {}).get('owner_decision') or {}
    return decision.get('status') == 'leave_deleted' and decision.get('reupload_allowed') is False


def build_review_queue(queue, receipts, manifests):
    """Only actual review candidates; receipt scheduling wins over stale queue rows."""
    result, seen = [], set()
    for key, receipt in receipts.items():
        if owner_left_deleted(manifests.get(key)):
            continue
        if receipt.get("status") != "uploaded" or receipt.get("publish_at_utc") or not receipt.get("video_id"):
            continue
        title = (manifests.get(key, {}).get("metadata") or {}).get("title")
        result.append({"id": key, "video_id": receipt["video_id"],
                       "title": receipt.get("title") or title or key,
                       "manifest": f"publishing/queue/{key}.json"})
        seen.add(key)
    for item in queue:
        key = item.get("id")
        if owner_left_deleted(manifests.get(key)):
            continue
        if item.get("status") != "review" or not key or key in seen:
            continue
        receipt = receipts.get(key, {})
        # An existing confirmed schedule is NEVER a new review, even if queue.json is stale.
        if (receipt.get("status") in ("scheduled", "published")
                or receipt.get("publish_at_utc") or not receipt.get("video_id")):
            continue
        result.append({"id": key, "video_id": receipt.get("video_id"),
                       "title": item.get("title") or (manifests.get(key, {}).get("metadata") or {}).get("title") or key})
        seen.add(key)
    return result



def add_pending_uploads(videos, receipts, manifests):
    """Expose confirmed YouTube uploads immediately, even if daily inventory lags.

    Receipt status is only evidence of PRIVATE upload or scheduling. It is NOT
    evidence that YouTube has published the video: only actual inventory/GET
    may set privacy=public. Keep pending analytics unknown, never fake views.
    """
    seen = {v.get("id") for v in videos}
    for key, receipt in sorted(receipts.items()):
        if owner_left_deleted(manifests.get(key)):
            continue
        if receipt.get("status") not in ("uploaded", "scheduled"):
            continue
        vid = receipt.get("video_id")
        if not isinstance(vid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid) or vid in seen:
            continue
        meta = (manifests.get(key) or {}).get("metadata") or {}
        if not isinstance(meta.get("title"), str) or not meta["title"].strip():
            continue
        category = str(meta.get("category_id", ""))
        format_name = ("Кино-Shorts" if category == "1" and meta.get("type") == "short"
                       else "Длинное" if meta.get("type") == "long"
                       else "Юмор/прочее")
        published_at = None
        scheduled_at = receipt.get("publish_at_utc") if receipt.get("status") == "scheduled" else None
        videos.append({
            "id": vid, "title": meta["title"], "published": published_at,
            "uploaded_at": receipt.get("uploaded_at"), "scheduled_at": scheduled_at,
            "privacy": "private", "duration": None, "format": format_name,
            "views": None, "engaged": None, "avp": None, "avd": None,
            "subs": None, "likes": None, "comments": None, "shares": None,
            "thumb": "i/private.svg",   # YouTube serves no thumbnail for private videos (was a 404 per card)
            "traffic": {}, "v48": None, "v7d": None, "engaged_views": None,
            "analytics_pending": True,
        })
        seen.add(vid)
    return videos


def studio_agents(root):
    """Agents of the studio (.claude/agents/m1lash-*.md) + chat messages agents/inbox|outbox/*.json for the site."""
    import re as _re
    agents = []
    for f in sorted((root / ".claude" / "agents").glob("m1lash-*.md")):
        t = f.read_text(encoding="utf-8")
        m = _re.search(r"^---\n(.*?)\n---", t, _re.S)
        meta = dict(_re.findall(r"^(\w+):\s*(.+)$", m.group(1), _re.M)) if m else {}
        agents.append({"id": meta.get("name", f.stem), "description": meta.get("description", "")})
    chat = []
    for box in ("inbox", "outbox"):
        for f in sorted((root / "agents" / box).glob("*.json"))[-80:]:
            try:
                m = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            m["box"] = box
            chat.append(m)
    chat.sort(key=lambda m: m.get("t", ""))
    return {"agents": agents, "chat": chat[-80:]}


def studio_buffer(schedule_state, queue, settings):
    """Запас на N дней вперёд: занят ли каждый слот 10:00 (кино) и 20:00 (скетч), + готовые без даты."""
    days = int(settings.get("buffer_days", 7) or 7)
    slots = settings.get("slots") or {}
    kino_h, sk_h = slots.get("kino", "10:00"), slots.get("sketch", "20:00")
    taken = set()
    for v in schedule_state.values():
        try:
            t = dt.datetime.fromisoformat(str(v["at"]).replace("Z", "+00:00")).astimezone(TZ)
            taken.add(t.strftime("%Y-%m-%d %H:%M"))
        except Exception:
            pass
    today = dt.datetime.now(TZ).date()
    grid = []
    for i in range(days):
        d = (today + dt.timedelta(days=i)).isoformat()
        grid.append({"day": d, "kino": f"{d} {kino_h}" in taken, "sketch": f"{d} {sk_h}" in taken})
    ready = sum(1 for q in queue if q.get("status") in ("ready", "review") and not q.get("slot"))
    covered = 0
    for g in grid:
        if g["kino"] and g["sketch"]:
            covered += 1
        else:
            break
    return {"days": days, "grid": grid, "ready_unscheduled": ready, "covered_days": covered}


def main():
    settings = load("publishing/studio_settings.json", {}) or {}
    latest = load("reports/youtube/latest.json", {}) or {}
    queue = (load("publishing/queue.json", {}) or {}).get("items", [])
    playlists = load("publishing/playlists.json", {}) or {}
    kino_ids = set(playlists.get("kino_shorts", {}).get("seed", []))
    receipts = {}
    for p in sorted((ROOT / "publishing" / "receipts").glob("*.json")):
        receipts[p.stem] = normalize_receipt(load(str(p.relative_to(ROOT)), {}))
    manifests = {p.stem: load(str(p.relative_to(ROOT)), {}) or {}
                 for p in (ROOT / "publishing/queue").glob("*.json")}
    requests = (load("publishing/schedule_requests.json", {}) or {}).get("requests", {})
    schedule_state = {}
    for key in set(manifests) | set(receipts) | set(requests):
        m, r, request = manifests.get(key, {}), receipts.get(key, {}), requests.get(key, {})
        at = request.get("at") or m.get("publish_at") or r.get("publish_at_utc")
        if not at:
            continue
        confirmed_at = r.get("publish_at_utc") if r.get("status") == "scheduled" else None
        schedule_state[key] = {"at": at, "confirmed_at": confirmed_at,
            "kind": (m.get("metadata") or {}).get("type", "short"),
            "title": (m.get("metadata") or {}).get("title", key), "video_id": r.get("video_id"),
            "request_id": request.get("request_id"),
            "updated_at": request.get("requested_at") or (m.get("schedule_request") or {}).get("requested_at") or "1970-01-01T00:00:00Z"}

    traffic = ((latest.get("traffic") or {}).get("videos") or {})
    csv_rows = {}
    try:
        import csv as _csv
        with open(ROOT / "reports/videos.csv", encoding="utf-8") as f:
            for r in _csv.DictReader(f):
                csv_rows[r.get("video_id")] = r
    except OSError:
        pass
    videos = []
    an = latest.get("videos", {}) or {}
    for inv in latest.get("inventory", []):
        vid = inv["video_id"]
        dur = seconds(inv.get("duration"))
        title = inv.get("title", "")
        a = an.get(vid, {}) or {}
        t = title.lower()
        if dur and dur > 180:
            fmt = "Длинное"
        elif vid in kino_ids or any(r.get("video_id") == vid and str((manifests.get(key, {}).get("metadata") or {}).get("category_id")) == "1" for key, r in receipts.items()) or re.search(r"сцена|фильм|\| во все|волк с уолл|стыковка|назвать сво", t):
            fmt = "Кино-Shorts"
        elif "притворись ботом" in t:
            fmt = "Притворись ботом"
        elif "новост" in t:
            fmt = "Новости ИИ"
        elif re.search(r"\bии\b|робот|нейросет|chatgpt|claude|бот|умн\w+ дом|кофемашин|пылесос|холодильник|колонк|чайник", t):
            fmt = "ИИ-скетчи"
        elif re.search(r"компьютер|древн|луну|самол|венер|батаре|заряд|бросил её|зеркал|мкс|гравитац|орбит", t):
            fmt = "Наука"
        else:
            fmt = "Юмор/прочее"
        stats = inv.get("statistics", {}) or {}
        videos.append({
            "id": vid, "title": title, "published": inv.get("published_at"), "privacy": inv.get("privacy"),
            "duration": dur, "format": fmt,
            "views": a.get("views") if a.get("views") is not None else int(stats.get("viewCount", 0) or 0),
            "engaged": a.get("engagedViews"), "avp": a.get("averageViewPercentage"),
            "avd": a.get("averageViewDuration"), "subs": a.get("subscribersGained"),
            "likes": a.get("likes") if a.get("likes") is not None else int(stats.get("likeCount", 0) or 0),
            "comments": a.get("comments"), "shares": a.get("shares"),
            "thumb": f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg" if inv.get("privacy") == "public" else "i/private.svg",
            "traffic": {r.get("insightTrafficSourceType"): r.get("views") for r in traffic.get(vid, []) if r.get("views")},
            "v48": int(csv_rows.get(vid, {}).get("views_48h") or 0) or None,
            "v7d": int(csv_rows.get(vid, {}).get("views_7d") or 0) or None,
            "engaged_views": a.get("engagedViews"),
        })
    videos = [v for v in videos if (v["duration"] or 0) > 0]
    videos = add_pending_uploads(videos, receipts, manifests)

    # Сводка по форматам
    by_fmt = {}
    for v in videos:
        if v["privacy"] != "public":
            continue
        f = by_fmt.setdefault(v["format"], {"format": v["format"], "n": 0, "views": 0, "avp": [], "subs": 0})
        f["n"] += 1
        f["views"] += v["views"] or 0
        f["subs"] += v["subs"] or 0
        if v["avp"] is not None:
            f["avp"].append(v["avp"])
    formats = []
    for f in by_fmt.values():
        formats.append({"format": f["format"], "n": f["n"], "avg_views": round(f["views"] / f["n"]) if f["n"] else 0,
                        "avg_avp": round(sum(f["avp"]) / len(f["avp"]), 1) if f["avp"] else None,
                        "subs": f["subs"]})
    formats.sort(key=lambda x: -x["avg_views"])

    # План на 14 дней
    today = dt.datetime.now(TZ).date()
    scheduled = {}
    for key, r in receipts.items():
        when = r.get("publish_at_utc")
        if r.get("status") in ("scheduled", "uploaded") and when:
            local = dt.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(TZ)
            scheduled[(local.date().isoformat(), local.strftime("%H:%M"))] = {"title": key, "status": r["status"],
                                                                                "video_id": r.get("video_id")}
    for q in queue:
        if q.get("slot"):
            d, t = q["slot"].split("T")
            scheduled.setdefault((d, t[:5]), {"title": q.get("title") or q["id"], "status": q.get("status")})
    # Сетка AGENTS §5 на 7 дней: занятые слоты + пустые (их надо заполнить).
    for mf in sorted((ROOT / "publishing" / "queue").glob("*.json")):
        m = load(str(mf.relative_to(ROOT)), {}) or {}
        if m.get("publish_at"):
            local = dt.datetime.fromisoformat(m["publish_at"].replace("Z", "+00:00")).astimezone(TZ)
            scheduled[(local.date().isoformat(), local.strftime("%H:%M"))] = {
                "title": (m.get("metadata") or {}).get("title") or mf.stem, "status": "pending", "id": mf.stem}
    # Only matching YouTube receipts confirm a date; a manifest alone is a request.
    scheduled = {}
    for key, state in schedule_state.items():
        at = dt.datetime.fromisoformat(state["at"].replace("Z", "+00:00")).astimezone(TZ)
        confirmed = state["confirmed_at"] and dt.datetime.fromisoformat(state["confirmed_at"].replace("Z", "+00:00")).astimezone(TZ) == at
        scheduled[(at.date().isoformat(), at.strftime("%H:%M"))] = {"id": key,
            "title": state["title"], "status": "scheduled" if confirmed else "pending", "video_id": state["video_id"]}
    plan = []
    now_local = dt.datetime.now(TZ)
    for i in range(7):
        day = today + dt.timedelta(days=i)
        slots = {tm: what for tm, what in GRID[day.weekday()]}
        for (d, tm), hit in scheduled.items():
            if d == day.isoformat():
                slots.setdefault(tm, "")
        for tm in sorted(slots):
            if i == 0 and tm <= now_local.strftime("%H:%M") and (day.isoformat(), tm) not in scheduled:
                continue
            hit = scheduled.get((day.isoformat(), tm))
            plan.append({"date": day.isoformat(), "time": tm, "what": slots[tm], "who": "",
                         "id": hit.get("id") if hit else None,
                         "title": hit["title"] if hit else None, "status": hit["status"] if hit else "пусто",
                         "video_id": hit.get("video_id") if hit else None})

    review = build_review_queue(queue, receipts, manifests)

    learn_md = (ROOT / "reports" / "learnings.md").read_text(encoding="utf-8") if (ROOT / "reports" / "learnings.md").exists() else ""
    weekly = sorted((ROOT / "reports" / "weekly").glob("*.md"))
    weekly_txt = weekly[-1].read_text(encoding="utf-8")[:4000] if weekly else ""

    ideas = load("reports/ideas/latest.json", {}) or {}
    pubs = sorted([v for v in videos if v["privacy"] == "public" and v["published"]], key=lambda v: v["published"])
    vals = [x.get("views") or 0 for x in (latest.get("recent_daily_views") or [])]
    spike = None
    if len(vals) >= 8:
        base = sum(vals[-8:-1]) / 7
        if base > 0 and vals[-1] >= 2 * base:
            spike = {"day": latest["recent_daily_views"][-1]["day"], "views": vals[-1], "avg7": round(base)}
    events = {"last_video": {"id": pubs[-1]["id"], "title": pubs[-1]["title"]} if pubs else None,
              "ideas_date": ideas.get("date"), "ideas_count": len(ideas.get("ideas", [])), "spike": spike}
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)).isoformat()
    fresh = [v for v in pubs if v["published"] >= cutoff and v["views"]]
    top = max(fresh, key=lambda v: v["views"]) if fresh else None
    events["top_recent"] = {"title": re.sub(r"\s*#\S+", "", top["title"]).strip(), "views": top["views"]} if top else None
    gradle = (ROOT / "android-widget/app/build.gradle.kts").read_text(encoding="utf-8")
    vc = re.search(r"versionCode = (\d+)", gradle)
    vn = re.search(r'versionName = "([^"]+)"', gradle)
    app = {"version": int(vc.group(1)) if vc else 0, "name": vn.group(1) if vn else "",
           "apk": "https://github.com/osminoog09-star/Shorts/releases/download/widget/m1lash-widget.apk"}
    pulse = load("reports/youtube/pulse.json", {}) or {}
    snaps = pulse.get("snapshots") or []
    live = None
    if snaps:
        cur = snaps[-1]
        T = lambda s: dt.datetime.fromisoformat(s["t"])
        def at(h, key):
            # значение «h часов назад»: линейно между соседними замерами (cron GitHub пропускает часы)
            tgt = T(cur) - dt.timedelta(hours=h)
            if tgt < T(snaps[0]):
                return None
            for a, b in zip(snaps, snaps[1:]):
                if T(a) <= tgt <= T(b):
                    span = (T(b) - T(a)).total_seconds() or 1
                    k = (tgt - T(a)).total_seconds() / span
                    return round(a[key] + (b[key] - a[key]) * k)
            return cur[key]
        def since(h, key):
            v = at(h, key)
            return None if v is None else cur[key] - v
        def ago(h):
            tgt = T(cur) - dt.timedelta(hours=h)
            return min(snaps, key=lambda s: abs((T(s) - tgt).total_seconds()))
        rec = (pulse.get("recent") or [])[:3]
        live = {"t": cur["t"], "subs": cur["subs"], "views": cur["views"],
                "views_1h": since(1, "views"), "views_12h": since(12, "views"), "subs_12h": since(12, "subs"),
                "views_24h": since(24, "views"), "subs_24h": since(24, "subs"),
                "span_h": round((dt.datetime.fromisoformat(cur["t"]) - dt.datetime.fromisoformat(ago(24)["t"])).total_seconds() / 3600, 2),
                "span_12h": round((dt.datetime.fromisoformat(cur["t"]) - dt.datetime.fromisoformat(ago(12)["t"])).total_seconds() / 3600, 2),
                "recent": [{**r, "views": cur["videos"].get(r["id"], 0),
                            "views_1h": cur["videos"].get(r["id"], 0) - ago(1)["videos"].get(r["id"], cur["videos"].get(r["id"], 0))}
                           for r in rec]}
    if live:
        dur = {r["id"]: seconds(r.get("duration")) for r in (pulse.get("recent") or [])}
        cur = snaps[-1]
        prev = snaps[-2] if len(snaps) > 1 else cur
        shorts = [r for r in (pulse.get("recent") or []) if (dur.get(r["id"]) or 0) and dur[r["id"]] <= 180]
        if shorts:
            r = shorts[0]
            live["fresh_short"] = {"id": r["id"], "title": re.sub(r"\s*#\S+", "", r["title"]).strip(),
                                   "views": cur["videos"].get(r["id"], 0),
                                   "views_1h": cur["videos"].get(r["id"], 0) - prev["videos"].get(r["id"], cur["videos"].get(r["id"], 0)),
                                   "published": r.get("published")}
    comments = pulse.get("comments") or []
    day_ago = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).isoformat()
    events["requests_24h"] = sum(1 for c in comments if "request" in c.get("flags", []) and (c.get("published") or "") >= day_ago[:19])
    events["to_me_24h"] = sum(1 for c in comments if "to_me" in c.get("flags", []) and (c.get("published") or "") >= day_ago[:19])
    exp = []
    try:
        for line in (ROOT / "reports/experiments.md").read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) >= 8 and cells[0] not in ("Старт",) and not set(cells[0]) <= set("-: "):
                exp.append(dict(zip(["start", "hypothesis", "videos", "control", "metric", "h48", "d7", "verdict"], cells[:8])))
    except OSError:
        pass
    ypp = load("reports/youtube/ypp.json")
    if ypp and live:
        ypp["live_subs"] = live["subs"]
    # Занятые слоты для режима «Авто»: publish_at из манифестов очереди (будущие).
    taken = []
    for mf in sorted((ROOT / "publishing" / "queue").glob("*.json")):
        m = load(str(mf.relative_to(ROOT)), {}) or {}
        if m.get("publish_at"):
            taken.append({"id": mf.stem, "at": m["publish_at"], "kind": (m.get("metadata") or {}).get("type")})
    meta = {mf.stem: (load(str(mf.relative_to(ROOT)), {}) or {}).get("metadata", {}) for mf in (ROOT / "publishing" / "queue").glob("*.json")}
    kinds = {k: m.get("type") for k, m in meta.items()}
    pending = {mf.stem for mf in (ROOT / "publishing" / "queue").glob("*.json")
               if (load(str(mf.relative_to(ROOT)), {}) or {}).get("publish_at")}
    review = [r for r in review if r["id"] not in pending]
    merged = {}
    for r in review:
        m = merged.setdefault(r["id"], {})
        for k, v in r.items():
            if v and (k not in m or not m[k] or (k == "title" and m[k] == r["id"])):
                m[k] = v
    review = list(merged.values())
    # Editorial holds are PRIVATE archive items, not review cards or candidates for Auto.
    held = {q.get("id") for q in queue if q.get("status") == "editorial_hold"}
    review = [r for r in review if r.get("id") not in held]
    for r in review:
        r["kind"] = kinds.get(r["id"]) or "short"
        m = meta.get(r["id"], {})
        r["slot_type"] = ("cartoon" if r["kind"] == "long" and m.get("studio_format") == "film_mult" else
                          "paused_long" if r["kind"] == "long" else
                          "movie" if m.get("category_id") == "1" else
                          "sketch" if m.get("category_id") == "23" else "off_grid")
        r["manifest"] = r.get("manifest") or (f"publishing/queue/{r['id']}.json" if r["id"] in kinds else None)
    ch = latest.get("channel_statistics", {}) or {}
    daily = latest.get("recent_daily_views", []) or []
    # Pending film work comes from the existing publishing queue and NOW checkpoint.
    work = [{"id": q.get("id"), "title": q.get("title") or q.get("id"),
             "format": q.get("kind") or "Shorts", "author": q.get("author") or "агент",
             "stage": q.get("stage") or ("исходник" if "SOURCE" in q.get("note", "") else "монтаж"),
             "note": q.get("note", "")}
            for q in queue if q.get("status") in ("draft", "in_work")]
    now_file = ROOT / "tasks" / "NOW.md"
    if now_file.is_file():
        text_now = now_file.read_text(encoding="utf-8")
        m = re.search(r"## GPT/Codex\s+### ([^\n]+)\s+Цель: ([^\n]+)", text_now)
        if m:
            work.append({"id": "gpt-checkpoint", "title": m.group(1),
                         "format": "Кино + длинное", "author": "GPT",
                         "stage": "монтаж / проверка", "note": m.group(2)})
    out = {
        "built": dt.datetime.now(TZ).strftime("%d.%m.%Y %H:%M"),
        "analytics_as_of": latest.get("last_observed_view_day"),
        "channel": {"subs": live["subs"] if live else int(ch.get("subscriberCount", 0) or 0),
                    "views": live["views"] if live else int(ch.get("viewCount", 0) or 0),
                    "videos": int(ch.get("videoCount", 0) or 0)},
        "daily": daily, "formats": formats,
        "videos": sorted(videos, key=lambda v: v["published"] or "", reverse=True),
        "plan": plan, "review": review, "work": work, "schedule_state": schedule_state,
        "recording_plan": load("publishing/recording_plan.json", {}),
        "learn": {"works": section(learn_md, "Работает"), "fails": section(learn_md, "Не работает"),
                  "hyp": section(learn_md, "Гипотезы на проверку")},
        "weekly": {"name": weekly[-1].stem if weekly else None, "text": weekly_txt},
        "ideas": ideas, "events": events, "app": app, "ypp": ypp, "best_times": load("publishing/best_times.json"), "taken": taken, "live": live, "comments": comments, "comments_status": (pulse.get("status") or {}).get("comments"), "experiments": exp, "recipes": [r for r in (load(str(f.relative_to(ROOT))) for f in sorted((ROOT / "skills").glob("*/recipe.json"))) if r],
        "playlists": {k: v.get("id") for k, v in playlists.items() if isinstance(v, dict)},
        "clip_requests": {"items": classify_requests(load("publishing/clip_requests.json", {"items": []}).get("items", []), film_lifecycle(ROOT))},
        "film_lifecycle": film_lifecycle(ROOT),
        "drive_folder": load("publishing/drive_folder.json", {"url": "", "scan_enabled": False}),
        "drive_scan": load("publishing/drive_scan.json", {"status": "not_configured", "items": []}),
        "hdrezka_intake": load("publishing/hdrezka_status.json", {"status": "not_started"}),
        "direct_movie_status": load("publishing/direct_movie_status.json", {"status": "not_started"}),
        "drive_auth": load("publishing/drive_auth_status.json", {"status": "not_connected", "connected": False}),
        "scene_candidates": load("publishing/scene_candidates.json", {"items": {}}),
        "studio_agents": studio_agents(ROOT),
        "studio_settings": {k: v for k, v in settings.items() if not k.startswith("_")},
        "studio_buffer": studio_buffer(schedule_state, queue, settings),
        "clip_sources": {k: v for k, v in (load("publishing/clip_sources.json", {}) or {}).items() if not k.startswith("_")},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print("studio data:", len(videos), "videos,", len(plan), "slots,", len(review), "to review")


if __name__ == "__main__":
    main()

