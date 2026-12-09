"""timeline.js для фильма: реальные длительности WAV из voice_ru (если есть), иначе оценка 2.4 слова/с.
python -I longform/map_ottoman/make_timeline.py <job.json> <voice_dir> <out.js>"""
import json, sys, re, wave
from pathlib import Path
job, vdir, out = sys.argv[1:4]
u = json.loads(Path(job).read_text(encoding='utf-8'))['utterances']
t, lines, real = 1.0, [], 0
for x in u:
    w = Path(vdir) / 'audio' / f"{x['id']}.wav"
    if w.exists():
        with wave.open(str(w)) as f: d = f.getnframes() / f.getframerate(); real += 1
    else:
        d = len(re.findall(r'\w+', x['text'])) / 2.4 + .3
    gap = 1.4 if x['id'].endswith('_001') and x['id'] != 'c1_001' else .35
    if x['id'].startswith(('c2_001', 'c3_001')): t += 3.0
    lines.append({'id': x['id'], 't0': round(t, 3), 't1': round(t + d, 3)}); t += d + gap
Path(out).write_text('window.TL=' + json.dumps({'dur': round(t + 4, 2), 'lines': lines}) + ';', encoding='utf-8')
print(out, 'dur', round(t + 4, 1), 's; real wav', real, '/', len(u))
