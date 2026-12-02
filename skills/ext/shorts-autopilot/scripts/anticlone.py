"""Anti-clone: is a new short too close to the ones already made?

python anticlone.py <folder> [--new id]
<folder>/<id>/script.txt and <folder>/<id>/<id>.mp4 (any resolution). Optional <folder>/topics.json: {"id": ["keyword", ...]}.
Compares every pair (or the new one with the rest) on four things. A pair is a CLONE when the text repeats, when the hook repeats together
with anything else, when palette and first frame both repeat, or when the same topic key is used twice. A missing script stops the check.
(Cut rhythm was tried and dropped: it came out alike for almost every pair of shorts, real clones or not.) It measures likeness, it is not YouTube's own check.
Needs: ffmpeg, numpy.
"""
import argparse, json, re, subprocess, sys
from itertools import combinations
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')
LIMIT = {'hook': 0.34, 'text': 0.30, 'palette': 0.80, 'first_frame': 0.80}
STOP = set('и в на но а что как его её ее он она они это то же не ни с со к у от до из за по для бы был была было так тут вот уже ещё еще года год который которая которые'.split())


def words(s):
    return [w[:6] for w in re.findall(r'[a-zа-яё0-9]+', s.lower()) if w not in STOP and len(w) > 2]


def frames(mp4, n=24):
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(mp4)], capture_output=True, text=True).stdout)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp4), '-vf', f'fps=10,scale=54:96', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54, 3).astype(np.float32)
    return a, dur


def hsv_hist(a):
    r, g, b = a[..., 0] / 255, a[..., 1] / 255, a[..., 2] / 255
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    s = d / (mx + 1e-6)
    hist, _ = np.histogramdd(np.stack([h.ravel(), s.ravel(), mx.ravel()], 1), bins=(16, 4, 4), range=((0, 1),) * 3)
    return hist / hist.sum()


def load(folder, k):
    text = (folder / k / 'script.txt').read_text(encoding='utf-8')
    if len(words(text)) < 15:
        sys.exit(f'{k}: no script to compare. Transcribe it first, otherwise a copied text passes unseen.')
    sent = [s for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s]
    q = {'hook': set(words(sent[0])), 'text': set(words(text))}
    mp4 = folder / k / f'{k}.mp4'
    if mp4.exists():
        a, dur = frames(mp4)
        a = a[:, :66]  # captions are the same in all shorts on purpose, so the lower third is left out
        q['palette'] = hsv_hist(a[::5])
        f = a[min(3, len(a) - 1)].mean(-1)
        q['first'] = (f - f.mean()) / (f.std() + 1e-6)
    return q


def jac(a, b):
    return len(a & b) / max(1, len(a | b))


def cmp(a, b):
    s = {'hook': jac(a['hook'], b['hook']), 'text': jac(a['text'], b['text'])}
    if 'palette' in a and 'palette' in b:
        s['palette'] = float(np.minimum(a['palette'], b['palette']).sum())
        s['first_frame'] = float((a['first'] * b['first']).mean())
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', type=Path)
    ap.add_argument('--new')
    args = ap.parse_args()
    ids = sorted(p.parent.name for p in args.folder.glob('*/script.txt'))
    tp = args.folder / 'topics.json'
    topics = json.loads(tp.read_text(encoding='utf-8')) if tp.exists() else {}
    Q = {k: load(args.folder, k) for k in ids}
    clones = 0
    for x, y in combinations(ids, 2):
        if args.new and args.new not in (x, y):
            continue
        s = cmp(Q[x], Q[y])
        over = [k for k, v in s.items() if v > LIMIT[k]]
        same = set(topics.get(x, [])) & set(topics.get(y, []))
        bad = 'text' in over or ('hook' in over and len(over) > 1) or {'palette', 'first_frame'} <= set(over) or bool(same)
        clones += bad
        print(f"{'CLONE' if bad else 'ok   '} {x:>10} / {y:<10}", ' '.join(f'{k} {v:.2f}{"!" if k in over else ""}' for k, v in s.items()), f'same topic: {", ".join(same)}' if same else '')
    print('RESULT:', 'CLONES' if clones else 'PASS', f'({clones})')
    sys.exit(1 if clones else 0)


main()
