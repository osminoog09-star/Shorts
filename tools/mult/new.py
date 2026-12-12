"""Scaffold a new M1lash cartoon on 2d-video: config, rig v5, the shared kit, plan/plates templates and a shot file.
Usage: python -X utf8 tools/mult/new.py <slug> "Название"
Then: voices (jobs/voice/<slug>_*.json) → story/plan.json → tools/mult/plates.py <slug> → tools/mult/layout.py → write shots
→ node 2d-video/render.mjs --project projects/<slug> --sheet → tools/mult/build.py <slug>."""
import json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; slug, title = sys.argv[1], sys.argv[2]
P = ROOT / "2d-video/projects" / slug
if P.exists(): sys.exit(f"{P} already exists")
for d in ("assets", "input", "story", "timeline", "scenes/rig", "scenes/lib", "scenes/shots", "out"): (P / d).mkdir(parents=True)
cfg = {"language": "ru", "speechLanguage": "ru", "title": title, "aspect": "9:16", "resolution": "1080p", "fps": 24, "style": "dusk",
       "voiceover": "input/voiceover.wav", "script": None, "duration": 0, "captions": True, "bars": None, "fadeIn": 0, "fadeOut": 0.4,
       "music": {"enabled": True, "gainDb": -18}, "sfx": {"enabled": True, "gainDb": -6}, "loudness": -14,
       "captionStyle": {"max": 3, "y": 1260, "size": 66}}
(P / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
shutil.copy(ROOT / "tools/mult/rig/person_den_v5.js", P / "scenes/rig/person.js")
shutil.copy(ROOT / "tools/mult/kit/mult.js", P / "scenes/lib/mult.js")
W = f"C:/M1lash/Работа/2d/{slug}"
plan = {"voice_dirs": [f"{W}/voice_den", f"{W}/voice_two"], "hook": ["КОГДА …", "…"], "question": ["Вопрос", "зрителю?"],
        "shots": [{"id": "s01", "line": "d1", "tail": 0.3, "sfx": [{"at": 0.05, "name": "whoosh", "gain": -12}], "amb": {"name": "roomtone", "gain": -32}},
                  {"id": "s02", "dur": 1.6, "sfx": [{"at": 0.4, "name": "impact", "gain": -10}]}]}
(P / "story/plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
(P / "story/plates.json").write_text(json.dumps({"setting": "", "plates": {"main": ["", 8001], "close": ["", 8002]}}, ensure_ascii=False, indent=1), encoding="utf-8")
shot = (ROOT / "tools/mult/kit/shot_template.js").read_text(encoding="utf-8").replace("__TITLE__", title).replace("__SLUG__", slug)
(P / f"scenes/shots/01_{slug}.js").write_text(shot, encoding="utf-8")
print(f"created {P}\nnext: fill story/plan.json (hook, question, shots) and story/plates.json, then plates.py / layout.py")
