"""Аудитор качества M1lash: все автоматические проверки готового ролика в один отчёт + материал для проверки глазами.
Скил: skills/m1lash-auditor/SKILL.md. Локально и бесплатно (ffmpeg, faster-whisper на ПК).

  python -X utf8 tools/qc/auditor.py <final.mp4> [--project 2d-video/projects/<slug>] [--out <dir>] [--no-asr]

Что меряет:
  file      длительность, размер кадра, fps, наличие звука, размер файла (<10 МБ для загрузки через Chrome)
  audio     skills/ext/watch/scripts/audio.py: LUFS, пик, клиппинг, стерео, тишина, провалы
  voice     ASR готового MP4 против текста сценария (manifest.json голосов): сходство, пропущенные/лишние слова,
            темп слов в секунду (норма 2–3,8), паузы между фразами
  picture   чёрные кадры, замершие куски (freezedetect), надписи ERROR/MISSING SHOT в логе рендера
  rhythm    tools/mult/rhythm.py (склейки, второй удар, первое слово, губы)
  sheets    кадр каждую секунду (sheet_*.png) и первые 3 с по 0,25 с (hook.png) — ОТКРЫТЬ И ПОСМОТРЕТЬ
Итог: report.md + report.json, вердикт PASS / WARN / FAIL по автоматике. Вердикт по смыслу, нейрослопу и
адекватности ставит агент после просмотра листов (чек-лист в скиле), автоматика его не заменяет."""
from __future__ import annotations

import argparse, difflib, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/ext/watch/scripts")); sys.path.insert(0, str(ROOT / "tools/mult"))
from audio import analyse_audio, markdown as audio_md  # noqa: E402


def probe(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,width,height,r_frame_rate",
                        "-of", "json", str(v)], capture_output=True, text=True)
    j = json.loads(r.stdout); vs = next((s for s in j["streams"] if s["codec_type"] == "video"), {})
    n, d = (vs.get("r_frame_rate") or "0/1").split("/")
    return {"duration": round(float(j["format"]["duration"]), 2), "mb": round(int(j["format"]["size"]) / 1048576, 2),
            "w": vs.get("width"), "h": vs.get("height"), "fps": round(float(n) / float(d or 1), 2),
            "audio": any(s["codec_type"] == "audio" for s in j["streams"])}


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def picture(v):
    out = {}
    e = ff(["-i", str(v), "-vf", "blackdetect=d=0.15:pix_th=0.08", "-an", "-f", "null", "-"])
    out["black"] = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)]
    e = ff(["-i", str(v), "-vf", "freezedetect=n=0.002:d=1.2", "-an", "-f", "null", "-"])
    st = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", e)]; en = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", e)]
    out["frozen"] = [(a, en[i] if i < len(en) else None) for i, a in enumerate(st)]
    return out


def stamp(p, k, cols=6, rows=2, step=1.0):
    """write the real second of each tile cell in its corner (cell i = second k + i*step)"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im)
        cw, ch = im.width // cols, im.height // rows
        try: font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
        except Exception: font = ImageFont.load_default()
        for i in range(cols * rows):
            x, y = (i % cols) * cw, (i // cols) * ch
            t = k + i * step; s = f"{int(t // 60)}:{t % 60:05.2f}" if step < 1 else f"{int(t // 60)}:{int(t % 60):02d}"
            d.rectangle([x + 4, y + 4, x + 12 + 11 * len(s), y + 28], fill=(0, 0, 0))
            d.text((x + 8, y + 5), s, fill=(255, 255, 255), font=font)
        im.save(p)
    except Exception as e:
        print("stamp failed:", p, e)


def sheets(v, dur, out):
    out.mkdir(parents=True, exist_ok=True); n = int(dur) + 1; per = 12; paths = []
    for k in range(0, n, per):
        p = out / f"sheet_{k:03d}.png"
        # no drawtext: on this Windows ffmpeg it hits Fontconfig and can segfault (exit 139); seconds are stamped with PIL
        ff(["-y", "-ss", str(k), "-t", str(per), "-i", str(v), "-vf", "fps=1,scale=270:-2,tile=6x2", "-frames:v", "1", str(p)])
        if p.exists():
            stamp(p, k); paths.append(str(p))
    h = out / "hook.png"
    ff(["-y", "-t", "3", "-i", str(v), "-vf", "fps=4,scale=270:-2,tile=6x2", "-frames:v", "1", str(h)])
    if h.exists(): stamp(h, 0, step=0.25)
    return paths + ([str(h)] if h.exists() else [])


def norm(t, lang="ru"):
    """lower-case words; digits spelled out (ASR writes «25», the script says «двадцать пять»)"""
    try:
        from num2words import num2words
        t = re.sub(r"\d+", lambda m: " " + num2words(int(m.group()), lang=lang).replace("-", " ") + " ", t)
    except Exception:
        pass
    return [w for w in re.sub(r"[^\wё ]+", " ", t.lower().replace("ё", "е")).split() if w != "and"]


def voice(v, project, lang, out, model_name="small"):
    script = []
    if project and (project / "timeline/sentences.json").exists():   # in timeline order, every speaker
        sj = json.loads((project / "timeline/sentences.json").read_text(encoding="utf-8"))
        script = [x["text"] for x in (sj["sentences"] if isinstance(sj, dict) else sj)]
    from faster_whisper import WhisperModel
    # CPU int8: ctranslate2 on this PC has no cublas64_12, and a 60 s Short takes ~20 s on CPU
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(v), language=lang, word_timestamps=True, vad_filter=False)
    words = [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or [])]
    heard = " ".join(w for _, _, w in words)
    (out / "asr.txt").write_text(heard, encoding="utf-8")
    r = {"heard": heard, "words": len(words)}
    if words:
        speech = sum(b - a for a, b, _ in words); r["wps"] = round(len(words) / max(0.1, speech), 2)
        gaps = [(round(words[i][1], 2), round(words[i + 1][0] - words[i][1], 2)) for i in range(len(words) - 1) if words[i + 1][0] - words[i][1] > 1.0]
        r["gaps"] = gaps; r["first_word"] = round(words[0][0], 2)
    if script:
        a, b = norm(" ".join(script), lang), norm(heard, lang)
        sm = difflib.SequenceMatcher(None, a, b); r["match"] = round(sm.ratio(), 3)
        r["missing"] = [" ".join(a[i1:i2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op in ("delete", "replace")][:12]
        r["extra"] = [" ".join(b[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op in ("insert", "replace")][:12]
        r["script"] = " / ".join(script)
    return r


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--project"); ap.add_argument("--out")
    ap.add_argument("--lang", default="ru"); ap.add_argument("--asr-model", default="small"); ap.add_argument("--no-asr", action="store_true"); a = ap.parse_args()
    v = Path(a.video); proj = Path(a.project) if a.project else None
    out = Path(a.out) if a.out else v.parent / f"audit_{v.stem}"; out.mkdir(parents=True, exist_ok=True)
    rep = {"video": str(v), "file": probe(v)}; F = rep["file"]; fail, warn = [], []
    vert = F["h"] and F["w"] and F["h"] > F["w"]
    if vert and (F["w"], F["h"]) != (1080, 1920): warn.append(f"кадр {F['w']}x{F['h']}, для Shorts нужен 1080x1920")
    if vert and F["duration"] > 60: warn.append(f"Shorts длиннее 60 с: {F['duration']} с")
    if F["mb"] > 10: warn.append(f"файл {F['mb']} МБ: через Chrome грузим < 10 МБ (_up.mp4)")
    if not F["audio"]: fail.append("нет звуковой дорожки")
    print("[auditor] audio…", file=sys.stderr); rep["audio"] = analyse_audio(v) if F["audio"] else {"ran": False, "flags": []}
    A = rep["audio"]
    if A.get("lufs") is not None and not (-16 <= A["lufs"] <= -11): warn.append(f"громкость {A['lufs']} LUFS вне −16…−11")
    if A.get("clipping"): fail.append("клиппинг звука")
    warn += [f"звук: {x}" for x in A.get("flags", []) if not x.startswith("too ")]
    print("[auditor] picture…", file=sys.stderr); rep["picture"] = picture(v)
    for s, e in rep["picture"]["black"]:
        (fail if e - s > 0.5 else warn).append(f"чёрный кадр {s:.2f}–{e:.2f} с")
    for s, e in rep["picture"]["frozen"]:
        warn.append(f"картинка замерла {s:.1f}–{e if e is None else round(e, 1)} с")
    if proj:
        from rhythm import check
        rep["rhythm"] = check(proj); warn += [x.replace("WARN ", "ритм: ") for x in rep["rhythm"]]
        log = proj / "out" / "render_errors.txt"
        if log.exists() and log.read_text(encoding="utf-8").strip(): fail.append("ошибки сцен в рендере: " + log.read_text(encoding="utf-8")[:200])
    silent = False
    if proj and (proj / "timeline/words.json").exists():
        wj = json.loads((proj / "timeline/words.json").read_text(encoding="utf-8")); silent = not (wj["words"] if isinstance(wj, dict) else wj)
    if silent:
        rep["voice"] = {"silent": True}
        warn.append("в ролике нет речи (немой мультик на музыке): у dobro так удержание до конца 0,27, худшее на канале")
    if not a.no_asr and F["audio"] and not silent:
        print("[auditor] ASR (faster-whisper small)…", file=sys.stderr)
        try:
            V = rep["voice"] = voice(v, proj, a.lang, out, a.asr_model)
            if "match" in V:
                if V["match"] < 0.8: fail.append(f"голос не совпадает со сценарием: {V['match']}")
                elif V["match"] < 0.9: warn.append(f"голос и сценарий совпадают на {V['match']} (проверить пропуски)")
            if V.get("wps") and not (2.0 <= V["wps"] <= 3.8): warn.append(f"темп речи {V['wps']} слов/с (норма 2–3,8)")
            if V.get("first_word") and V["first_word"] > 0.6: warn.append(f"первое слово на {V['first_word']} с")
            if not proj:  # with a project, rhythm.py already flags only the gaps with no cut and no sound event
                for t, g in V.get("gaps", []): warn.append(f"пауза в речи {g} с после {t} с (в кадре должно идти действие)")
        except Exception as exc:
            rep["voice"] = {"error": str(exc)}; warn.append(f"ASR не запустился: {exc}")
    print("[auditor] sheets…", file=sys.stderr); rep["sheets"] = sheets(v, F["duration"], out)
    if len(rep["sheets"]) < 2: fail.append("листы кадров не сделаны: смотреть нечего, аудит неполный")
    rep["fail"], rep["warn"] = fail, warn; rep["verdict_auto"] = "FAIL" if fail else ("WARN" if warn else "PASS")
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    L = [f"# Аудит: {v.name}", "", f"**Автоматика: {rep['verdict_auto']}**. Смысл, нейрослоп и озвучку агент проверяет по листам и чек-листу скила `m1lash-auditor`.", "",
         f"- {F['w']}x{F['h']} @ {F['fps']} fps, {F['duration']} с, {F['mb']} МБ", ""]
    L += ["## FAIL", ""] + ([f"- {x}" for x in fail] or ["- нет"]) + ["", "## WARN", ""] + ([f"- {x}" for x in warn] or ["- нет"]) + [""]
    if rep.get("voice") and "heard" in rep["voice"]:
        V = rep["voice"]; L += ["## Голос", "", f"- совпадение со сценарием: {V.get('match', 'нет сценария')}, темп {V.get('wps')} слов/с, первое слово {V.get('first_word')} с"]
        if V.get("missing"): L.append(f"- в сценарии, но не слышно: {V['missing']}")
        if V.get("extra"): L.append(f"- слышно, но нет в сценарии: {V['extra']}")
        L += ["", f"Услышано: {V['heard']}", ""]
    L += [audio_md(A) if A.get("ran") else "", "## Листы кадров (открыть все)", ""] + [f"- `{p}`" for p in rep["sheets"]] + [""]
    L += ["## Ручная проверка (заполнить агенту)", "", "| пункт | итог | где (с) | что не так |", "|---|---|---|---|"]
    L += [f"| {x} | | | |" for x in ["хук 0–2 с понятен без звука", "история: завязка → поворот → развязка", "нейрослоп в фонах (руки, текст, лица, склейки панелей)",
                                      "герои: руки ≥4 пальцев, лица, одежда одинаковые во всех сценах", "губы и взгляд по речи", "текст на экране: опечатки, обрезки, наложения",
                                      "озвучка: ударения, обрывы, чужие голоса, роботизм", "музыка и шумы: не глушат речь, нет щелчков", "финал и вопрос зрителю"]]
    (out / "report.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L)); print(f"\nAUDIT {rep['verdict_auto']} → {out / 'report.md'}")


if __name__ == "__main__":
    main()
