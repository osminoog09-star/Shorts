"""Audio pass for /watch (M1lash addition, 12.12.2026): what the soundtrack does, measured with ffmpeg only (local, free).

analyse_audio(video, start, end) -> dict with
  loudness   integrated LUFS, true peak dBTP, LRA (EBU R128)
  clipping   samples at full scale, peak/RMS dBFS
  stereo     channels, L/R correlation (≈1 → mono in stereo, < 0 → phase trouble)
  silence    gaps below -40 dBFS ≥ 0.35 s, dead-air share, first sound / first loud moment
  curve      momentary loudness per second + sudden drops/jumps ≥ 8 LU (mix holes, music cut, voice too quiet)
  flags      human-readable problems for the report ("dead air 2.1 s at 0:05", "starts silent 0.9 s", ...)
Numbers are measurements, not a listening verdict: for "does it sound good" use the earshot skill on top."""
from __future__ import annotations

import json, re, subprocess
from pathlib import Path


def _ff(args: list[str]) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stderr


def _range(start, end):
    a = []
    if start: a += ["-ss", f"{start:.3f}"]
    if end: a += ["-to", f"{end:.3f}"]
    return a


def has_audio(video) -> bool:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index,channels",
                        "-of", "json", str(video)], capture_output=True, text=True)
    try: return bool(json.loads(r.stdout).get("streams"))
    except Exception: return False


def analyse_audio(video, start: float | None = None, end: float | None = None) -> dict:
    v = str(video)
    if not has_audio(v):
        return {"ran": False, "reason": "no audio stream", "flags": ["NO AUDIO TRACK"]}
    rng = _range(start, end); off = start or 0.0
    out: dict = {"ran": True}
    # EBU R128: integrated, LRA, true peak, plus short-term loudness every 100 ms
    e = _ff(["-v", "verbose", *rng, "-i", v, "-vn", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"])
    m = re.search(r"Integrated loudness:\s+I:\s+(-?[\d.]+|-inf)", e); out["lufs"] = float(m.group(1)) if m and m.group(1) != "-inf" else None
    m = re.findall(r"LRA:\s+(-?[\d.]+)\s+LU", e); out["lra"] = float(m[-1]) if m else None  # last = summary, not a frame line
    m = re.search(r"True peak:\s+Peak:\s+(-?[\d.]+|-inf)", e); out["true_peak"] = float(m.group(1)) if m and m.group(1) != "-inf" else None
    rows = re.findall(r"t:\s*([\d.]+)\s+TARGET.*?M:\s*(-?[\d.]+|-inf)\s+S:\s*(-?[\d.]+|-inf)", e)
    def per_second(col):
        d: dict[int, list[float]] = {}
        for r_ in rows:
            if r_[col] != "-inf": d.setdefault(int(float(r_[0])), []).append(float(r_[col]))
        return [(k + off, round(sum(x) / len(x), 1)) for k, x in sorted(d.items())]
    mom = per_second(1)          # momentary 400 ms: when sound starts
    curve = per_second(2)[3:]    # short-term 3 s: the mix level (first 3 s still fill the window)
    out["curve"] = curve
    jumps = []
    for (t0, a), (t1, b) in zip(curve, curve[1:]):
        if a > -40 and abs(b - a) >= 6: jumps.append({"t": t1, "from": a, "to": b})
    out["jumps"] = jumps
    # peaks / clipping / RMS
    a = _ff([*rng, "-i", v, "-vn", "-af", "astats=measure_overall=Peak_level+RMS_level+Number_of_samples+Flat_factor+Peak_count:measure_perchannel=none", "-f", "null", "-"])
    g = lambda k: (re.findall(rf"{k}:\s*(-?[\d.]+|-inf)", a) or [None])[-1]
    out["peak_dbfs"] = float(g("Peak level dB")) if g("Peak level dB") not in (None, "-inf") else None
    out["rms_dbfs"] = round(float(g("RMS level dB")), 1) if g("RMS level dB") not in (None, "-inf") else None
    pc = g("Peak count"); out["peak_count"] = int(float(pc)) if pc else None
    out["clipping"] = bool(out["peak_dbfs"] is not None and out["peak_dbfs"] > -0.05 and (out["peak_count"] or 0) > 8)
    # stereo: channel count + L/R correlation
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels,sample_rate,codec_name", "-of", "json", v],
                       capture_output=True, text=True)
    s0 = (json.loads(r.stdout).get("streams") or [{}])[0]; out["channels"] = s0.get("channels"); out["sample_rate"] = s0.get("sample_rate"); out["codec"] = s0.get("codec_name")
    if (out["channels"] or 1) >= 2:
        p = _ff([*rng, "-i", v, "-vn", "-af", "aphasemeter=video=0,ametadata=print:key=lavfi.aphasemeter.phase", "-f", "null", "-"])
        ph = [float(x) for x in re.findall(r"lavfi\.aphasemeter\.phase=(-?[\d.]+)", p)]
        out["stereo_corr"] = round(sum(ph) / len(ph), 2) if ph else None
    # silence / dead air
    sd = _ff([*rng, "-i", v, "-vn", "-af", "silencedetect=noise=-40dB:d=0.35", "-f", "null", "-"])
    ss = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", sd)]; se = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", sd)]
    gaps = []
    for i, s in enumerate(ss):
        e_ = se[i] if i < len(se) else None
        gaps.append({"start": round(max(0, s) + off, 2), "end": round(e_ + off, 2) if e_ is not None else None})
    out["silences"] = gaps
    total = (end - start) if (start is not None and end) else (curve[-1][0] - off + 1 if curve else None)
    sil = sum(((g_["end"] or (off + (total or 0))) - g_["start"]) for g_ in gaps)
    out["dead_air_share"] = round(sil / total, 3) if total else None
    out["first_sound"] = round(gaps[0]["end"], 2) if gaps and gaps[0]["start"] <= off + 0.05 and gaps[0]["end"] else round(off, 2)
    loud = [t for t, s in mom if s > -30]; out["first_loud_s"] = loud[0] if loud else None
    # flags in plain words
    f = []
    if out["lufs"] is not None:
        if out["lufs"] < -18: f.append(f"too quiet: {out['lufs']} LUFS (Shorts/YouTube ≈ -14)")
        if out["lufs"] > -10: f.append(f"too loud: {out['lufs']} LUFS")
    if out["true_peak"] is not None and out["true_peak"] > -1.0: f.append(f"true peak {out['true_peak']} dBTP > -1 (codec may clip)")
    if out["clipping"]: f.append(f"clipping: {out['peak_count']} samples at full scale")
    if out.get("stereo_corr") is not None and out["stereo_corr"] < 0.2: f.append(f"stereo phase problem: L/R correlation {out['stereo_corr']}")
    if out["first_sound"] and out["first_sound"] - off > 0.5: f.append(f"starts silent: first sound at {out['first_sound']:.2f}s")
    for g_ in gaps:
        if g_["end"] and g_["end"] - g_["start"] >= 1.2 and g_["start"] > off + 0.1:
            f.append(f"dead air {g_['end'] - g_['start']:.1f}s at {g_['start']:.1f}s")
    for j in jumps:
        if j["to"] < j["from"]: f.append(f"loudness drop {j['from']}→{j['to']} LU at {j['t']}s (mix hole / music cut?)")
        else: f.append(f"loudness jump {j['from']}→{j['to']} LU at {j['t']}s")
    out["flags"] = f
    return out


def markdown(a: dict) -> str:
    if not a.get("ran"):
        return f"## Audio\n\n_No audio analysed: {a.get('reason')}._\n"
    L = ["## Audio (measured, ffmpeg)", "",
         f"- Loudness: **{a.get('lufs')} LUFS**, true peak {a.get('true_peak')} dBTP, LRA {a.get('lra')} LU, RMS {a.get('rms_dbfs')} dBFS",
         f"- Channels: {a.get('channels')} @ {a.get('sample_rate')} Hz ({a.get('codec')})" + (f", L/R correlation {a.get('stereo_corr')}" if a.get('stereo_corr') is not None else ""),
         f"- First sound: {a.get('first_sound')} s · first loud (> -30 LUFS momentary): {a.get('first_loud_s')} s · dead air share: {a.get('dead_air_share')}",
         f"- Silences ≥0.35 s below -40 dBFS: {len(a.get('silences', []))}", ""]
    L += ["**Flags:**", ""] + ([f"- {x}" for x in a["flags"]] or ["- none"]) + [""]
    if a.get("curve"):
        L += ["Short-term (3 s) loudness per second (LUFS): " + " ".join(f"{int(t)}s:{s}" for t, s in a["curve"]), ""]
    L += ["_Measurements only. Voice quality, music fit and mix balance by ear: earshot skill (timeline / critique)._", ""]
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    r = analyse_audio(sys.argv[1]); print(markdown(r))
