"""Station 6: the mechanical half of the check; the agent looks at sheet.jpg for the rest.
python check.py out_dir rules.json
rules: {"min_s": 15, "max_s": 60, "banned_words": [], "required_hashtags": [], "min_tags": 3, "max_tags": 5, "ad_mark": "#ad" or null, "language": "en", "forbidden": ["..."]}"""
import json, re, subprocess, sys
from pathlib import Path


def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", str(f)], capture_output=True, text=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return float(j["format"]["duration"]), v["width"], v["height"], any(s["codec_type"] == "audio" for s in j["streams"])


def loudness(f):
    err = subprocess.run(["ffmpeg", "-i", str(f), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


def main(out_d, rules_f):
    R = json.loads(Path(rules_f).read_text(encoding="utf-8"))
    used, rep, bad = [], [], 0
    for d in sorted(p for p in Path(out_d).iterdir() if (p / "video.mp4").exists()):
        pick = json.loads((d / "pick.json").read_text(encoding="utf-8"))
        dur, w, h, has_a = probe(d / "video.mp4")
        cap = (d / "caption.txt").read_text(encoding="utf-8")
        tags = re.findall(r"#\w+", cap)
        e = []
        if not R.get("min_s", 0) <= dur <= R.get("max_s", 999): e.append(f"длина {dur:.1f} с")
        if (w, h) != (1080, 1920): e.append(f"размер {w}x{h}")
        if not has_a: e.append("нет звука")
        else:
            l = loudness(d / "video.mp4")
            if not -17 <= l <= -12: e.append(f"громкость {l}")
        low = (cap + " " + pick["title"]).lower()
        e += [f"запрещённое слово: {b}" for b in R.get("banned_words", []) if b.lower() in low]
        e += [f"нет {t}" for t in R.get("required_hashtags", []) if t.lower() not in [x.lower() for x in tags]]
        if not R.get("min_tags", 0) <= len(tags) <= R.get("max_tags", 99): e.append(f"хэштегов {len(tags)}")
        if R.get("ad_mark") and R["ad_mark"].lower() not in cap.lower(): e.append(f"нет пометки {R['ad_mark']}")
        if any(min(pick["end"], b) - max(pick["start"], a) > 3 for a, b in used): e.append("пересекается с другим клипом")
        used.append((pick["start"], pick["end"]))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "video.mp4"), "-vf", f"fps=8/{dur:.2f},scale=270:-1,tile=8x1", "-frames:v", "1", "-update", "1", str(d / "sheet.jpg")])
        bad += bool(e)
        rep.append(f"{'НАЗАД' if e else 'ОК   '} {d.name} {dur:.1f} с: {'; '.join(e) or 'правила соблюдены, смотри sheet.jpg'}")
    print("\n".join(rep))
    (Path(out_d) / "report.md").write_text("\n".join("- " + r for r in rep), encoding="utf-8")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
