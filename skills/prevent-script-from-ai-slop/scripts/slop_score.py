"""Automatic half of the AI-slop score for a video script (0-100). The other half is judged by Claude with references/rubric.md.

python slop_score.py script.md [--past old_scripts/] [--wps 2.4] [--mode sketch] [--json out.json]

M1lash: script and --past may also be voice jobs jobs/voice/*.json (text of "utterances" is used).
--wps 2.4 = studio voice E (~140 words/min). --mode sketch = character dialogue comedy: no penalty for
missing "но/поэтому" links or for an even rhythm of short lines (those rules are for narration).

--past: folder with the channel's earlier scripts (.md/.txt). Measures how templated the new one is against them.
Shot notes in [brackets] and lines starting with # are ignored.
"""
import argparse, json, re, statistics, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--past"); ap.add_argument("--wps", type=float, default=2.4)
ap.add_argument("--json"); ap.add_argument("--mode", choices=["narration", "sketch"], default="narration")
a = ap.parse_args()


def clean(t):
    t = re.sub(r"\[[^\]]*\]", " ", t)
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("#"))


def read_script(p):
    p = Path(p); raw = p.read_text(encoding="utf-8", errors="replace")
    if p.suffix.lower() == ".json":  # M1lash voice job
        try:
            return "\n".join(u.get("text", "") for u in json.loads(raw).get("utterances", []))
        except (ValueError, AttributeError):
            return ""
    return raw


text = clean(read_script(a.file))
if len(re.findall(r"\w+", text)) < 5:
    sys.exit("slop_score: в сценарии меньше 5 слов, оценивать нечего (пустой файл или не тот формат)")
low = text.lower()
words = re.findall(r"[a-zа-яё0-9]+(?:[-'][a-zа-яё0-9]+)*", low)
W = max(len(words), 1)
sents = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", " ".join(text.split())) if s.strip()]
lens = [len(s.split()) for s in sents] or [0]

# ---------- tells: (name, regex, weight) ----------
TELLS = [
    ("«не просто X, а Y» / «это не X. это Y»", r"\bне (просто|только|лишь)\b[^.!?]{0,60}\b(а|но и)\b|\bэто не\b[^.!?]{1,40}[.!]\s+это\b|\bnot (just|only)\b[^.!?]{0,60}\bbut\b", 3),
    ("разгон перед сутью", r"(вот что (самое )?(интересное|главное|важно)|и тут начинается|самое интересное впереди|готовы\?|поехали[.!]|but here'?s the|here'?s the (thing|kicker))", 2),
    ("ИИ-словарь", r"\b(погрузимся|погрузиться в|давайте разбер[её]мся|в современном мире|в эпоху|ключев(ой|ая|ое|ые|ую)|уникальн\w+|невероятн\w+|удивительн\w+|поистине|играет (важную|ключевую) роль|явля(ется|ются)|представляет собой|неотъемлем\w+|широк\w+ спектр\w*|новые горизонты|революционн\w+|настоящ\w+ прорыв\w*|стоит отметить|важно (понимать|отметить)|таким образом|в заключение|подводя итог|не что иное|своего рода|раскро\w+ (тайн|секрет)\w*|путешестви\w+ в мир|мир \w+ полон|загадочн\w+ мир|delve|tapestry|testament|pivotal|realm|unlock|unleash|game.changer|seamless|embark|ever.evolving)\b", 2),
    ("раздутая значимость", r"(навсегда изменил\w*|изменил\w* (вс[её]|мир|историю)|войд(ёт|ет) в историю|changed everything|forever changed)", 2),
    ("безымянный авторитет", r"\b(учёные|ученые|эксперты|исследования|специалисты) (говорят|считают|утверждают|показывают|доказали)\b|\b(experts|scientists|studies) (say|agree|show)\b", 2),
    ("глубокомысленный вывод", r"(иногда (самые|именно)|ведь главное(,| —| в жизни| это)|в конце концов,? (вс[её])|и это меняет вс[её]|в этом вся суть|и в этом (его|её|их) сила|жизнь (учит|показывает))", 3),
    ("остатки чата", r"(конечно[!,]|вот (ваш |твой )?сценарий|надеюсь,? это помож|отличный вопрос|certainly!|i hope this helps)", 4),
    ("слабый старт", r"\A\s*(привет|всем привет|друзья|в этом видео|сегодня (мы )?(поговорим|расскажу|разберём)|давайте|представьте( себе)?|hey guys|in this video)", 4),
    ("шаблонная концовка", r"(пишите в комментариях|не забудьте подписаться|ставьте лайк|like and subscribe|а что думаете вы)", 2),
    ("пассив без субъекта", r"\b(было принято решение|было решено|была проведена|было (сделано|обнаружено|установлено))\b", 1),
    ("пустое деепричастие", r",\s*(подчёркивая|подчеркивая|открывая новые|демонстрируя|отражая|highlighting|showcasing|underscoring)\b", 2),
    ("вода/оговорки", r"\b(в какой-то степени|как правило|в целом|по сути|так или иначе|на самом деле)\b", 1),
    ("тире-связка", r" — ", 0.5),
]
hits, tell_pts = [], 0.0
for name, pat, wgt in TELLS:
    for m in re.finditer(pat, text, re.I | re.M):
        ctx = text[max(0, m.start() - 30):m.end() + 30].replace("\n", " ").strip()
        hits.append((name, ctx)); tell_pts += wgt
density = tell_pts / W * 100  # weighted tells per 100 words

# ---------- A. human language (25) ----------
sd = statistics.pstdev(lens) if len(lens) > 1 else 0
long_s = [s for s in sents if len(s.split()) > 22]
triads = re.findall(r"\b\w+, \w+ и \w+\b", text)
A = 25 - min(15, density * 3) - (4 if sd < 3.5 and len(lens) > 5 and a.mode != "sketch" else 0) - min(4, len(long_s)) - (2 if len(triads) > 2 else 0)
starts = [s.split()[0].lower() for s in sents if s.split()]
rep_start = [w for w in set(starts) if starts.count(w) >= 4 and w not in ("но", "и", "поэтому", "but", "so", "and")]
A -= 2 * len(rep_start)

# ---------- C. specificity (auto part of 20 -> 12 here) ----------
nums = len(re.findall(r"\d+(?:[.,]\d+)?|\b(один|два|три|четыре|пять|шесть|семь|восемь|девять|десять|сто|тысяч\w*|миллион\w*|миллиард\w*|половин\w*)\b", low))
caps = len(re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZА-ЯЁ][a-zа-яё]{2,}", text))  # proper names not at sentence start (rough)
spec = (nums + caps) / W * 100
C_auto = max(0, min(12, spec * 1.5))

# ---------- D. logic links (auto part of 15 -> 6 here) ----------
link_rx = r"^(но|однако|поэтому|так что|потому что|и тогда|тогда|зато|вот только|в итоге|but|so|however|because|then)\b"
links = sum(1 for s in sents if re.match(link_rx, s, re.I))
link_share = links / max(len(sents), 1)
D_auto = 6 if link_share >= 0.25 or a.mode == "sketch" else round(6 * link_share / 0.25, 1)

# ---------- E. hook (auto part of 15 -> 5 here) ----------
first = sents[0] if sents else ""
E_auto = 5
if re.search(TELLS[7][1], text, re.I): E_auto -= 4
if len(first.split()) > 25: E_auto -= 2
if first.endswith("?") and len(first.split()) < 5: E_auto -= 1
E_auto = max(0, E_auto)

# ---------- B. template vs own past scripts (auto part of 20 -> 10 here) ----------
B_auto, sim_report = None, []
if a.past:
    def shingles(t, n=4):
        ws = re.findall(r"[a-zа-яё0-9]+", clean(t).lower()); return {" ".join(ws[i:i + n]) for i in range(len(ws) - n + 1)}
    me = shingles(text)
    first_me = " ".join(re.findall(r"[a-zа-яё]+", low)[:12])
    for p in sorted(Path(a.past).glob("*")):
        if p.suffix.lower() not in (".md", ".txt", ".json") or p.resolve() == Path(a.file).resolve(): continue
        o = shingles(read_script(p))
        j = len(me & o) / max(len(me | o), 1)
        sim_report.append((round(j * 100, 1), p.name))
    sim_report.sort(reverse=True)
    top = sim_report[0][0] if sim_report else 0
    B_auto = 10 if top < 3 else 7 if top < 6 else 4 if top < 12 else 0

auto = dict(A_language=round(max(0, A), 1), C_specificity_auto=round(C_auto, 1), D_links_auto=D_auto, E_hook_auto=E_auto,
            B_template_auto=B_auto)
auto_max = 25 + 12 + 6 + 5 + (10 if B_auto is not None else 0)
auto_sum = sum(v for v in auto.values() if v is not None)

print("=== Автоматическая проверка ===")
print(f"слов: {W}, фраз: {len(sents)}, хронометраж при {a.wps} сл/с: {W / a.wps:.0f} с")
print(f"средняя фраза {statistics.mean(lens):.1f} сл., разброс σ={sd:.1f}, длинных (>22): {len(long_s)}")
print(f"плотность ИИ-штампов: {density:.1f} баллов на 100 слов (норма < 1.5)")
print(f"конкретика (числа + имена): {spec:.1f} на 100 слов (хорошо ≥ 6)")
print(f"связки Но/Поэтому/Однако в начале фраз: {links}/{len(sents)} ({link_share:.0%}, хорошо ≥ 25 %)")
print(f"первая фраза: «{first[:120]}»")
if sim_report: print("похожесть на прошлые сценарии (4-граммы, %):", ", ".join(f"{n} {s}" for s, n in sim_report[:5]))
if rep_start: print("часто повторяющиеся начала фраз:", rep_start)
if triads: print("тройки «X, Y и Z»:", triads[:5])
for s in long_s: print(f"длинная фраза ({len(s.split())} сл.): {s[:100]}…")
print("\n--- Найденные штампы ---")
for n, c in hits: print(f"[{n}] …{c}…")
print("\n--- Баллы автоматической части ---")
for k, v in auto.items(): print(f"{k}: {v if v is not None else 'нет --past, оценивает Claude'}")
print(f"ИТОГО авто: {auto_sum:.1f} из {auto_max}. Остальное ({100 - auto_max}) оценивает Claude по references/rubric.md")
if a.json:
    Path(a.json).write_text(json.dumps(dict(auto=auto, auto_sum=auto_sum, auto_max=auto_max, words=W, density=round(density, 2),
                                            specificity=round(spec, 2), link_share=round(link_share, 2), similar=sim_report[:5],
                                            hits=hits), ensure_ascii=False, indent=1), encoding="utf-8")
