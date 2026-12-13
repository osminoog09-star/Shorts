"""Разбор Shorts похожих каналов.
  python -X utf8 tools/research/donor_history.py C:/M1lash/Работа/donors/hist

Читает из папки:
  sample.jsonl         ролики с датой, просмотрами, лайками, комментариями, длиной (tools/research/donor_sample.py, yt-dlp)
  channels_chrome.csv  (необязательно) медиана, пятые части ленты от новых к старым, доли ×3/×10 и топ по страницам Shorts в Chrome
Считает: медиану по кварталам (рост канала), длину против просмотров, лайки и комментарии на просмотр,
выбросы ×3 и ×10 от медианы канала, приёмы в названиях выбросов против обычных роликов.
Удержание чужих роликов YouTube не публикует: здесь только косвенные признаки."""
import csv, json, re, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path

hist = Path(sys.argv[1] if len(sys.argv) > 1 else "C:/M1lash/Работа/donors/hist")

STOP = set("и в на с по не а что как это я ты мы он она они у за из от до о к для же ли бы так все всё the a of to in shorts анимация".split())
def words(t): return [w for w in re.findall(r"[a-zа-яё]+", t.lower()) if len(w) > 2 and w not in STOP]
def tags(t):
    t2 = t.lower(); out = []
    if "?" in t: out.append("вопрос в названии")
    if "…" in t or "..." in t: out.append("многоточие-обрыв")
    if re.search(r"\bкогда\b", t2): out.append("«когда…»")
    if re.search(r"мам|папа|бабушк|родител|сын|доч", t2): out.append("семья")
    if re.search(r"школ|учител|урок|садик|доск", t2): out.append("школа/садик")
    if re.search(r"автобус|такси|маршрут|поезд|метро|остановк|водител", t2): out.append("транспорт")
    if re.search(r"робот|\bии\b|нейросет|\bai\b", t2): out.append("робот/ИИ")
    if re.search(r"часть\s*\d|ч\.\s*\d|part", t2): out.append("серия/часть")
    if re.search(r"суть|глазами|тип[ыа]? ", t2): out.append("«вся суть / глазами / типы»")
    if re.search(r"но финал|оказал|перевернул|поплатил", t2): out.append("обещание поворота")
    if re.search(r"[A-ZА-ЯЁ]{4,}", t) and sum(c.isupper() for c in t) > 0.5 * sum(c.isalpha() for c in t): out.append("капслок")
    if re.search(r"[\U0001F300-\U0001FAFF]", t): out.append("эмодзи")
    return out

def q(d): return f"{d[:4]}Q{(int(d[4:6]) - 1) // 3 + 1}"
def dur_bucket(s): return "≤15" if s <= 15 else "16–30" if s <= 30 else "31–45" if s <= 45 else "46–60" if s <= 60 else ">60"

rows = [json.loads(l) for l in (hist / "sample.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
rows = [r for r in rows if r.get("views") is not None and r.get("date")]
by = defaultdict(list)
for r in rows: by[r["channel"]].append(r)

res = {"sample_videos": len(rows), "channels": {}, "titles": None}
titled = []  # (title, ratio to channel median)
for ch, vs in by.items():
    med = st.median(v["views"] for v in vs)
    quarters = defaultdict(list); durs = defaultdict(list)
    for v in vs:
        quarters[q(v["date"])].append(v["views"])
        if v.get("dur"): durs[dur_bucket(v["dur"])].append(v["views"])
        titled.append((v.get("title") or "", v["views"] / med if med else 0))
    lk = [v["likes"] / v["views"] for v in vs if v.get("likes") is not None and v["views"]]
    cm = [v["comments"] / v["views"] for v in vs if v.get("comments") is not None and v["views"]]
    res["channels"][ch] = {
        "n": len(vs), "median": int(med), "subs": vs[0].get("subs"),
        "by_quarter": {k: [len(x), int(st.median(x))] for k, x in sorted(quarters.items())},
        "by_duration": {k: [len(x), int(st.median(x))] for k, x in sorted(durs.items())},
        "likes_per_view": round(st.median(lk), 4) if lk else None, "comments_per_view": round(st.median(cm), 5) if cm else None,
        "x3": sum(v["views"] >= 3 * med for v in vs), "x10": sum(v["views"] >= 10 * med for v in vs),
        "top": [(v["views"], round(v["views"] / med, 1), v["id"], v["date"], v.get("dur"), (v.get("title") or "")[:70])
                for v in sorted(vs, key=lambda v: -v["views"])[:5]]}

cc = hist / "channels_chrome.csv"
if cc.exists():
    ch_rows = list(csv.DictReader(cc.open(encoding="utf-8"), delimiter=";"))
    res["chrome"] = ch_rows
    for r in ch_rows: titled.append((r["top1_title"], float(r["top1_views"]) / max(1, float(r["median"]))))

# duration across all channels: views relative to own channel median
rel = defaultdict(list)
for ch, vs in by.items():
    med = res["channels"][ch]["median"] or 1
    for v in vs:
        if v.get("dur"): rel[dur_bucket(v["dur"])].append(v["views"] / med)
res["duration_rel"] = {k: [len(x), round(st.median(x), 2)] for k, x in sorted(rel.items())}

out_t = [t for t, r in titled if r >= 3]; norm_t = [t for t, r in titled if r < 3]
def share(lst, key): c = Counter(); [c.update(set(key(t))) for t in lst]; return c
ct, cn = share(out_t, tags), share(norm_t, tags)
res["titles"] = {"outliers": len(out_t), "normal": len(norm_t),
                 "tag_lift": sorted(((k, round(ct[k] / max(1, len(out_t)), 3), round(cn[k] / max(1, len(norm_t)), 3)) for k in set(ct) | set(cn)), key=lambda r: -(r[1] - r[2]))}
out = hist / "analysis.json"; out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

print(f"видео с датой {len(rows)}, каналов {len(by)}")
for ch, c in sorted(res["channels"].items(), key=lambda kv: -kv[1]["median"]):
    print(f"\n{ch} n={c['n']} med={c['median']} подписчики={c['subs']} лайк/просм={c['likes_per_view']} комм/просм={c['comments_per_view']} x3={c['x3']} x10={c['x10']}")
    print("  кварталы:", " ".join(f"{k}:{n}/{m}" for k, (n, m) in c["by_quarter"].items()))
    print("  длина:", " ".join(f"{k}:{n}/{m}" for k, (n, m) in c["by_duration"].items()))
print("\nдлина против медианы своего канала:", res["duration_rel"])
print(f"\nприём | доля в выбросах ({len(out_t)}) | доля в обычных ({len(norm_t)})")
for k, a, b in res["titles"]["tag_lift"]: print(f"  {k:28} {a:6} {b:6}")
print(f"\n→ {out}")
