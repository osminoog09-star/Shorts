"""Выборка метаданных Shorts похожих каналов (yt-dlp, только чтение, бесплатно).
Из hist/<channel>.txt (views|id|title, новые сверху) берёт N роликов равномерно по истории + 15 самых свежих,
для каждого через yt-dlp достаёт дату, просмотры, длительность, лайки, комментарии. Пишет hist/sample.jsonl.
  python -X utf8 tools/research/donor_sample.py C:/M1lash/Работа/donors/hist 60"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import yt_dlp

hist = Path(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 60
out = hist / "sample.jsonl"; done = set()
if out.exists():
    for l in out.read_text(encoding="utf-8").splitlines():
        try: done.add(json.loads(l)["id"])
        except Exception: pass
jobs = []
for f in sorted(hist.glob("UC*.txt")):
    ids = [l.split("|")[1] for l in f.read_text(encoding="utf-8", errors="ignore").splitlines() if l.count("|") >= 2]
    if len(ids) < 10: continue
    pick = set(ids[:15]); step = max(1, len(ids) / N)
    pick |= {ids[int(i * step)] for i in range(min(N, len(ids)))}
    jobs += [(f.stem, i, ids.index(i), len(ids)) for i in pick if i not in done]
print(f"{len(jobs)} videos to fetch", file=sys.stderr)
opts = {"quiet": True, "no_warnings": True, "skip_download": True, "extractor_args": {"youtube": {"lang": ["ru"]}}}

def one(j):
    ch, vid, pos, total = j
    try:
        with yt_dlp.YoutubeDL(opts) as y: d = y.extract_info(f"https://www.youtube.com/shorts/{vid}", download=False)
        return {"ch": ch, "id": vid, "pos": pos, "total": total, "date": d.get("upload_date"), "views": d.get("view_count"),
                "likes": d.get("like_count"), "comments": d.get("comment_count"), "dur": d.get("duration"), "title": d.get("title"),
                "channel": d.get("channel"), "subs": d.get("channel_follower_count")}
    except Exception as e:
        return {"ch": ch, "id": vid, "error": str(e)[:120]}

with ThreadPoolExecutor(8) as ex, open(out, "a", encoding="utf-8") as fh:
    for k, r in enumerate(ex.map(one, jobs)):
        fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
        if k % 100 == 0: print(k, file=sys.stderr)
print("done", file=sys.stderr)
