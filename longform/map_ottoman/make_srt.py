"""SRT из задания озвучки и таймлайна фильма. python -I make_srt.py <job.json> <cues.json> <out.srt>
Длинные реплики режутся на 2 строки по ~42 знака; одна реплика = один титр."""
import json, sys, textwrap
from pathlib import Path
job, cues, out = sys.argv[1:4]
U = {u['id']: u['text'] for u in json.loads(Path(job).read_text(encoding='utf-8'))['utterances']}
L = json.loads(Path(cues).read_text(encoding='utf-8'))['lines']
ts = lambda s: f"{int(s//3600):02d}:{int(s%3600//60):02d}:{int(s%60):02d},{int(round(s%1*1000)) % 1000:03d}"
rows = []
for i, ln in enumerate(L, 1):
    lines = textwrap.wrap(U[ln['id']], 42)
    if len(lines) > 2:  # длинную реплику делим на 2 титра пропорционально длине
        half = (len(lines) + 1) // 2; parts = [lines[:half], lines[half:]]
        a, b = ln['t0'], ln['t1']; k = sum(map(len, parts[0])) / sum(map(len, lines)); m = a + (b - a) * k
        rows += [(a, m, parts[0]), (m, b, parts[1])]
    else:
        rows.append((ln['t0'], ln['t1'], lines))
Path(out).write_text(''.join(f"{n}\n{ts(a)} --> {ts(b)}\n" + '\n'.join(t) + '\n\n' for n, (a, b, t) in enumerate(rows, 1)), encoding='utf-8')
print(out, len(rows), 'cues')
