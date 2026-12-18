"""Render an approved local cut with fixed, isolated ffmpeg inputs."""
import json
import os
import re
import subprocess
import textwrap

import en_voice
from youtube_en import check, metadata


def media_env():
    return {k:v for k,v in os.environ.items() if k in (
        "PATH", "HOME", "LANG", "LC_ALL", "SystemRoot", "TEMP", "TMP", "TMPDIR", "FONTCONFIG_PATH")}


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_format",
        "-show_streams", "-of", "json", str(path)], env=media_env(), timeout=30))


def timestamp(ms):
    minutes, rest = divmod(ms, 60000)
    sec, frac = divmod(rest, 1000)
    return f"00:{minutes:02}:{sec:02},{frac:03}"


def subtitles(cues, duration):
    lines, prev = [], 0
    for i, (start, end, text) in enumerate(cues, 1):
        check(type(start) is int and type(end) is int and prev <= start < end <= duration,
              "Invalid cue timing")
        check(300 <= end-start and start-prev <= 3000, "Caption gap or rapid flash")
        check(re.search("[a-zA-Z]", text) and not re.search(r"[<>{}\\\x00-\x1f]", text),
              "Invalid caption")
        wrapped = textwrap.wrap(text, width=23)
        check(len(wrapped) <= 2, "Caption too long")
        lines.extend([str(i), timestamp(start)+" --> "+timestamp(end), *wrapped, ""])
        prev = end
    check(lines and duration-prev <= 3000, "Incomplete captions")
    return "\n".join(lines)+"\n"


def render(folder, job, work):
    metadata(job)
    start, ms = job["start_ms"], job["duration_ms"]
    check(type(ms) is int and 10000 <= ms <= 60000 and type(start) is int and start >= 0,
          "Unsupported cut")
    source = folder/"source.mp4"
    logo = folder/"logo.png"
    info = probe(source)
    check("mp4" in info["format"]["format_name"] and
          float(info["format"]["duration"])*1000 >= start+ms, "Source too short")
    check(probe(logo)["streams"][0]["codec_name"]=="png", "Invalid logo")
    (work/"en.srt").write_text(subtitles(job["captions"], ms), encoding="utf8")
    args = ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-n",
            "-ss", str(start/1000), "-protocol_whitelist", "file", "-i", str(source),
            "-protocol_whitelist", "file", "-i", str(logo)]
    audio = "0:a:0"
    if job["voice"] != "original":
        check(job["synthetic"] and job.get("allow_ai") is True, "No voice replacement")
        speech = work/"voice.wav"
        en_voice.speak(job, speech)
        length = float(probe(speech)["format"]["duration"])
        check(ms/1000-1 <= length <= ms/1000, "Speech does not fit cut")
        args += ["-i", str(speech)]
        audio = "2:a:0"
    focus = job.get("focus", 0.5)
    check(type(focus) in (float,int) and 0 <= focus <= 1, "Invalid framing")
    graph = (f"[0:v:0]fps=30,scale=1080:1920:force_original_aspect_ratio=increase,"
             f"crop=1080:1920:(iw-ow)*{focus}:(ih-oh)/2,setsar=1[base];"
             "[1:v]scale=188:130:force_original_aspect_ratio=decrease[logo];"
             "[base][logo]overlay=48:110:eof_action=repeat,"
             "drawtext=font='DejaVu Sans':text='AD':fontsize=40:fontcolor=white:"
             "box=1:boxborderw=12:boxcolor=black@0.8:x=w-tw-80:y=126,"
             "subtitles=en.srt:force_style='FontName=DejaVu Sans,FontSize=10,"
             "Bold=1,Outline=1,Shadow=0,Alignment=2,MarginV=62'[out]")
    dest = work/"short.mp4"
    subprocess.run(args + ["-filter_complex", graph, "-map", "[out]", "-map", audio,
                   "-map_metadata", "-1", "-map_chapters", "-1", "-af", "apad=pad_dur=1",
                   "-t", str(ms/1000), "-c:v", "libx264", "-threads", "3", "-preset", "veryfast",
                   "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                   "-ar", "48000", "-movflags", "+faststart", str(dest)], cwd=work, env=media_env(), check=True, timeout=600)
    video, sound = probe(dest)["streams"]
    check((video["codec_name"],video["width"],video["height"],sound["codec_name"]) ==
          ("h264",1080,1920,"aac"), "Invalid output format")
    check(all(abs(float(x["duration"])-ms/1000)<0.12 for x in (video,sound)), "Incomplete output")
    return dest
