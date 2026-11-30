"""Prosody liveliness stats for WAV files (pitch range in semitones, loudness variation, pauses).

Usage: python tools/voice/prosody_stats.py <wav or folder> [...] [--json out.json]
Monotone narration usually has F0 std < ~2 st and p5-p95 range < ~7 st; lively speech ~3+ st and 9-14 st.
"""
import json, sys
from pathlib import Path
import numpy as np
import librosa


def stats(path):
    y, sr = librosa.load(path, sr=16000, mono=True)
    f0, voiced, _ = librosa.pyin(y, fmin=60, fmax=400, sr=sr, frame_length=1024, hop_length=160)
    f0 = f0[voiced & ~np.isnan(f0)]
    if len(f0) < 20:
        return None
    st = 12 * np.log2(f0 / np.median(f0))
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=160)[0]
    db = 20 * np.log10(rms + 1e-6)
    active = db > db.max() - 35
    pause = (~active).astype(int)
    # pauses longer than 150 ms
    runs, cur = [], 0
    for p in pause:
        if p: cur += 1
        else:
            if cur: runs.append(cur)
            cur = 0
    long_pauses = [r for r in runs if r * 0.01 >= 0.15]
    dur = len(y) / sr
    return {
        "file": str(path), "sec": round(dur, 2),
        "f0_median_hz": round(float(np.median(f0)), 1),
        "f0_std_st": round(float(np.std(st)), 2),
        "f0_range_st": round(float(np.percentile(st, 95) - np.percentile(st, 5)), 2),
        "loud_std_db": round(float(np.std(db[active])), 2),
        "pauses_per_10s": round(len(long_pauses) / dur * 10, 2),
    }


def main(argv):
    out = None
    if "--json" in argv:
        i = argv.index("--json"); out = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    files = []
    for a in argv:
        p = Path(a)
        files += sorted(p.rglob("*.wav")) if p.is_dir() else [p]
    rows = [r for r in (stats(f) for f in files) if r]
    for r in rows:
        print(f"{r['f0_std_st']:5.2f} st  range {r['f0_range_st']:5.2f}  loud±{r['loud_std_db']:4.1f} dB  pauses/10s {r['pauses_per_10s']:4.1f}  {r['sec']:5.1f}s  {Path(r['file']).name}")
    if rows:
        m = {k: round(float(np.mean([r[k] for r in rows])), 2) for k in ("f0_std_st", "f0_range_st", "loud_std_db", "pauses_per_10s")}
        print("MEAN", m)
    if out:
        Path(out).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
