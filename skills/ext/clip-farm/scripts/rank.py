"""Station 1: score campaigns the person saved. Input: campaigns.json (the agent fills it from inbox/). Output: campaigns.csv and a table.

Fields per campaign: name, type (cpm|pool|post|retainer), rate, budget, left, min_views, min_payout, cap, platforms (list), days_open,
median_views (what fresh clips of this person get on SMALL channels, measured by the agent), bans (list), geo, pool_views, pool_min_views, open (bool).
Unknown = null. Nothing is guessed."""
import csv, json, sys
from pathlib import Path

FEE = 0.10
RISKY = ("casino", "gambling", "betting", "казино", "ставки", "guaranteed profit")


def score(c):
    flags, kind = [], c.get("type", "cpm")
    net = (c.get("rate") or 0) * (1 - FEE)
    if kind == "pool":
        net = round((c.get("budget") or 0) / c["pool_views"] * 1000 * (1 - FEE), 3) if c.get("pool_views") else 0
        flags.append("пул: ставка падает с каждым чужим клипом")
    need = c.get("pool_min_views") if kind == "pool" else c.get("min_views")
    if need is None and c.get("min_payout") and c.get("rate"):
        need = int(c["min_payout"] / c["rate"] * 1000)
    if need is None: flags.append("минимум не указан")
    unknown, need = need is None, need or 0
    med = c.get("median_views")
    left = c.get("left")
    share = left / c["budget"] if left is not None and c.get("budget") else None
    days = None
    if share is not None and c.get("days_open") and c["budget"] > left:
        days = round(left / ((c["budget"] - left) / c["days_open"]), 1)
    if not c.get("open", True): flags.append("закрыта")
    if share is not None and share < 0.15: flags.append("бюджет почти кончился")
    if days is not None and days < 4: flags.append(f"хватит примерно на {days} дн.")
    if med is not None and need and med < need: flags.append(f"обычный клип ({med}) ниже минимума ({need})")
    if med is None: flags.append("спрос не измерен")
    if any(r in " ".join(map(str, c.get("bans", []) + [c.get("name", "")])).lower() for r in RISKY): flags.append("рискованная тема")
    if len(c.get("platforms", [])) < 2: flags.append("мало площадок")
    clip = 0 if med is None or med < need else min(c.get("cap") or 1e9, med / 1000 * (c.get("rate") or net / (1 - FEE))) * (1 - FEE)
    stop = "закрыта" in flags or any(f.startswith(("обычный клип", "рискованная")) for f in flags)
    return {"кампания": c["name"], "тип": kind, "за 1000 после комиссии": round(net, 2), "до первой выплаты": "?" if unknown else need, "обычный клип": med, "выйдет за обычный клип $": round(clip, 2),
            "осталось %": None if share is None else round(share * 100), "хватит дней": days, "потолок $": c.get("cap"), "решение": "НЕ БЕРИ" if stop else ("ПРОВЕРЬ" if flags else "БЕРИ"), "почему": "; ".join(flags) or "всё в порядке"}


def main(src="campaigns.json", out="campaigns.csv"):
    rows = [score(c) for c in json.loads(Path(src).read_text(encoding="utf-8"))]
    order = {"БЕРИ": 0, "ПРОВЕРЬ": 1, "НЕ БЕРИ": 2}
    rows.sort(key=lambda r: (order[r["решение"]], -r["выйдет за обычный клип $"], -r["за 1000 после комиссии"]))
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"{r['решение']:8} {r['кампания'][:34]:34} ${r['за 1000 после комиссии']}/1K  от {r['до первой выплаты']} просм.  {r['почему']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
