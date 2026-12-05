"""Аудит озвучки (решение Дениса 05.12.2026: «в скил для роликов запиши, что надо делать аудит аудио»).

Проверяет каждую реплику папки озвучки (manifest.json от scripts/studio_voice_tts.py или denis_voice_tts.py):
  1. Текст: faster-whisper по словам → пропущенные / лишние / заменённые слова, отдельно «съеденные окончания»
     (тот же корень, другое окончание). Цифры в тексте — предупреждение (писать словами).
  2. Ударения и трудные слова: слова из tools/voice/pronunciation_rules.json → «проверить на слух».
  3. Темп: символов в секунду (норма 8–18), паузы внутри фразы > 0,6 с, тишина в начале/конце > 0,35 с.
  4. Чистота: клиппинг (пик ≥ −0,3 dBFS), щелчки (резкий скачок сэмпла), обрыв в конце (громко в последних 40 мс).
  5. Живость: разброс высоты (F0 std, полутона; < 2 = монотонно), средняя высота.
Итог: <dir>/audit.json + audit.md, по каждой реплике PASS / WARN / FAIL и что исправить. FAIL = переозвучить.

usage: python tools/voice/audit.py <voice_out_dir> [--lang ru|en]
"""
import json, re, sys, unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import librosa

RULES = Path(__file__).with_name("pronunciation_rules.json")
WHISPER = Path("C:/M1lash/models/faster-whisper-small")


def words(t):
    t = unicodedata.normalize("NFKC", t).lower().replace("ё", "е")
    return re.findall(r"[а-яa-z0-9]+", t)


def phon(w):
    """Грубая фонетика: безударные о/а, е/и/я, ы/и и оглушение на конце слышатся одинаково."""
    w = w.replace("о", "а").replace("я", "и").replace("е", "и").replace("ы", "и")
    return re.sub(r"[бвгдзж]$", lambda m: "пфктсш"["бвгдзж".index(m.group())], w)


def diff(exp, got):
    out = []
    sm = SequenceMatcher(None, exp, got)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal":
            continue
        e, g = exp[a1:a2], got[b1:b2]
        if op == "replace" and len(e) == len(g):
            for x, y in zip(e, g):
                if y.isdigit() and not x.isdigit():
                    continue  # распознавание пишет числа цифрами: «десять» = «10», не ошибка
                stem = len(x) >= 4 and x[:max(3, len(x) - 3)] == y[:max(3, len(x) - 3)]
                t = "reduction" if phon(x) == phon(y) else ("ending" if stem else "word")
                out.append({"type": t, "expected": x, "heard": y})
        else:
            out.append({"type": {"delete": "missing", "insert": "extra"}.get(op, "word"),
                        "expected": " ".join(e), "heard": " ".join(g)})
    return out


def audit_line(wav, text, aliases, asr, lang, rules):
    y, sr = librosa.load(str(wav), sr=24000, mono=True)
    dur = len(y) / sr
    issues, fixes = [], []
    # 1. text
    segs, _ = asr.transcribe(str(wav), language=lang, beam_size=5, word_timestamps=True,
                             condition_on_previous_text=False)
    segs = list(segs)
    heard = " ".join(s.text.strip() for s in segs).strip()
    best = min(([text] + list(aliases)), key=lambda x: len(diff(words(x), words(heard))))
    d = diff(words(best), words(heard))
    sim = SequenceMatcher(None, " ".join(words(best)), " ".join(words(heard))).ratio()
    for x in d:
        if x["type"] == "reduction":
            issues.append(f"безударная гласная: «{x['expected']}» слышно как «{x['heard']}» (проверить ударение на слух)")
        elif x["type"] == "ending":
            issues.append(f"окончание: «{x['expected']}» → слышно «{x['heard']}»")
        elif x["type"] == "missing":
            issues.append(f"пропущено: «{x['expected']}»")
        elif x["type"] == "extra":
            issues.append(f"лишнее: «{x['heard']}»")
        else:
            issues.append(f"слово: «{x['expected']}» → «{x['heard']}»")
    if re.search(r"\d", text):
        issues.append("цифры в тексте"); fixes.append("написать числа словами в задании")
    # 2. hard words
    for w in words(text):
        for k, v in rules.get("check_by_ear", {}).items():
            if w.startswith(k):
                issues.append(f"проверить на слух: «{w}» ({v})")
    # 3. tempo, pauses
    letters = len("".join(words(text)))
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=240)[0]
    db = 20 * np.log10(rms + 1e-6)
    act = db > db.max() - 32
    idx = np.where(act)[0]
    lead = idx[0] * 0.01 if len(idx) else dur
    tail = dur - (idx[-1] + 1) * 0.01 if len(idx) else dur
    speech = (idx[-1] - idx[0] + 1) * 0.01 if len(idx) else 0.0
    cps = letters / max(speech, 0.1)
    if cps < 8: issues.append(f"медленно: {cps:.1f} букв/с"); fixes.append("rate 1.05–1.1 или переозвучить")
    if cps > 18: issues.append(f"быстро/зажёвано: {cps:.1f} букв/с"); fixes.append("переозвучить, разбить фразу")
    gaps, cur = [], 0
    for a in act[idx[0]:idx[-1] + 1] if len(idx) else []:
        if not a: cur += 1
        else:
            if cur: gaps.append(cur * 0.01)
            cur = 0
    long_gaps = [g for g in gaps if g > 0.6]
    if long_gaps: issues.append(f"длинная пауза внутри: {max(long_gaps):.2f} с")
    if lead > 0.35 or tail > 0.35: issues.append(f"тишина по краям: {lead:.2f}/{tail:.2f} с"); fixes.append("обрезать края (assemble делает сам)")
    # 4. cleanliness
    peak = float(np.abs(y).max()) if len(y) else 0.0
    if peak >= 0.966: issues.append(f"клиппинг: пик {20*np.log10(peak+1e-9):.1f} dBFS")
    jumps = int(np.sum(np.abs(np.diff(y)) > 0.5))
    if jumps: issues.append(f"щелчки: {jumps}")
    end = y[-int(0.04 * sr):] if len(y) > sr * 0.04 else y
    if len(end) and np.sqrt(np.mean(end ** 2)) > 0.25 * (peak + 1e-9):
        issues.append("обрыв в конце (звук не затухает)"); fixes.append("переозвучить или добавить fade 30 мс")
    # 5. liveliness
    f0, v, _ = librosa.pyin(librosa.resample(y, orig_sr=sr, target_sr=16000), fmin=75, fmax=450, sr=16000,
                            frame_length=1024, hop_length=160)
    f0 = f0[v & ~np.isnan(f0)]
    f0_std = float(np.std(12 * np.log2(f0 / np.median(f0)))) if len(f0) > 20 else None
    f0_med = float(np.median(f0)) if len(f0) > 20 else None
    if f0_std is not None and f0_std < 2.0 and len(words(text)) >= 4:
        issues.append(f"монотонно: разброс {f0_std:.1f} пт"); fixes.append("переозвучить (другой дубль) или живее текст/знаки")
    hard = sim < 0.85 or any(x["type"] in ("missing", "ending", "word") for x in d) or long_gaps or peak >= 0.966 or jumps > 2
    verdict = "FAIL" if hard else ("WARN" if issues else "PASS")
    if hard and "переозвучить" not in " ".join(fixes):
        fixes.append("переозвучить строку (studio_voice_tts --takes больше) или переписать слово")
    return {"text": text, "heard": heard, "asr_similarity": round(sim, 3), "verdict": verdict, "issues": issues,
            "fixes": sorted(set(fixes)), "dur": round(dur, 2), "letters_per_s": round(cps, 1),
            "f0_median_hz": round(f0_med, 1) if f0_med else None, "f0_std_st": round(f0_std, 2) if f0_std else None}


def main():
    d = Path(sys.argv[1])
    lang = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else None
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    lang = lang or man.get("language", "ru")
    rules = json.loads(RULES.read_text(encoding="utf-8")) if RULES.is_file() else {}
    from faster_whisper import WhisperModel
    asr = WhisperModel(str(WHISPER) if WHISPER.is_dir() else "small", device="cpu", compute_type="int8")
    rows = []
    for u in man["utterances"]:
        r = audit_line(d / u["source_file"], u["text"], u.get("asr_text_aliases", []), asr, lang, rules)
        r["id"] = u["id"]; rows.append(r)
        print(r["verdict"], u["id"], "|", u["text"], "|", "; ".join(r["issues"]) or "ok", flush=True)
    summ = {k: sum(r["verdict"] == k for r in rows) for k in ("PASS", "WARN", "FAIL")}
    (d / "audit.json").write_text(json.dumps({"job_id": man.get("job_id"), "summary": summ, "lines": rows},
                                             ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# Аудит озвучки {man.get('job_id')}: PASS {summ['PASS']} · WARN {summ['WARN']} · FAIL {summ['FAIL']}", ""]
    for r in rows:
        md.append(f"- **{r['verdict']}** `{r['id']}` «{r['text']}» → «{r['heard']}» · {r['letters_per_s']} букв/с · "
                  f"F0 {r['f0_median_hz']} Гц ±{r['f0_std_st']} пт")
        for i in r["issues"]: md.append(f"  - {i}")
        for f in r["fixes"]: md.append(f"  - исправить: {f}")
    (d / "audit.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("AUDIT", summ)
    return 1 if summ["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
