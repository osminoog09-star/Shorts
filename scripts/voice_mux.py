#!/usr/bin/env python3
"""Lay Denis-voice lines (denis-voice-tts artifact) onto a finished body MP4 (picture + SFX, no voice).
usage: voice_mux.py jobs/mux/<id>.json <voice_dir> <voice_manifest.json> <out_dir>
config: {"body": "videos/x_body.mp4", "out": "x_ru", "voice_gain_db": 3,
         "lines": [{"id": "k1", "at": 18.12}]}
optional: "line_lufs": -17 (every line gets a static gain to this loudness instead of voice_gain_db),
          "voice_af": "ffmpeg filters for the voice only", "copy_video": true, "master_af": "filters instead of the default".
Only lines with asr_pass true are used; a missing/failed line is NO-GO (no substitute voice)."""
import json, re, subprocess, sys
from pathlib import Path

cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
vdir, man, out = Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")), Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)


def line_gain(wav):
    """Static gain (dB) that brings one clean line to cfg["line_lufs"]; short lines are measured looped."""
    if "line_lufs" not in cfg:
        return cfg.get("voice_gain_db", 3)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-stream_loop", "5", "-i", str(wav), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    return round(max(-12, min(18, cfg["line_lufs"] - lufs)), 2)


assert man.get("speaker") == "denis" and man.get("voice_id") == "denis-qwen3tts-reference-v1", "NO-GO: not Denis voice"
utt = {u["id"]: u for u in man["utterances"]}
inputs, parts, report = ["-i", cfg["body"]], [], []
for n, line in enumerate(cfg["lines"], start=1):
    u = utt.get(line["id"])
    if not u or u.get("asr_pass") is False:
        sys.exit(f"NO-GO: line {line['id']} missing or ASR failed")
    wav = next(vdir.rglob(line["id"] + ".wav"))
    inputs += ["-i", str(wav)]
    ms = int(round(line["at"] * 1000))
    gain = line_gain(wav)
    voice_af = "," + cfg["voice_af"] if cfg.get("voice_af") else ""
    parts.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB{voice_af},adelay={ms}|{ms}[l{n}]")
    report.append({"id": line["id"], "at": line["at"], "text": u.get("text"), "asr_text": u.get("asr_text"),
                   "asr_similarity": u.get("asr_similarity"), "speaker": "denis", "voice_id": man["voice_id"],
                   "engine": man.get("engine"), "rate": u.get("rate"), "source_file": u.get("source_file")})
master = cfg.get("master_af", "loudnorm=I=-15:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.79:level=false,aresample=48000")
labels = "".join(f"[l{n}]" for n in range(1, len(cfg["lines"]) + 1))
fc = ";".join(parts) + f";[0:a]aresample=48000,aformat=channel_layouts=stereo[b];[b]{labels}amix=inputs={len(cfg['lines']) + 1}:normalize=0:duration=first,{master}[a]"
dst = out / (cfg["out"] + ".mp4")
cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
       *(["-c:v", "copy"] if cfg.get("copy_video") else
         ["-c:v", "libx264", "-preset", "slow", "-crf", str(cfg.get("crf", 23)), "-pix_fmt", "yuv420p",
          "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]),
       "-c:a", "aac", "-b:a", cfg.get("audio_bitrate", "192k"), "-ar", "48000", "-movflags", "+faststart", str(dst)]
subprocess.run(cmd, check=True)
(out / "mux_report.json").write_text(json.dumps({"out": dst.name, "body": cfg["body"], "lines": report,
                                                 "owner_hearing": "pending"}, ensure_ascii=False, indent=2), encoding="utf-8")
print("MUX_OK", dst, dst.stat().st_size)
