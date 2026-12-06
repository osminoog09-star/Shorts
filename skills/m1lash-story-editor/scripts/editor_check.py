#!/usr/bin/env python3
"""Read-only rough VO timing, timeline continuity, and Russian editing cues."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

VOICE = re.compile(r"^\s*VO\s*\[([^\]]+)\]\s*:\s*(.+?)\s*$", re.I)
SCENE = re.compile(r"^##\s+(S\d+)\s*\|\s*(\d{1,3}:[0-5]\d)\s*[–—-]\s*(\d{1,3}:[0-5]\d)\s*(?:\|.*)?$", re.I)
WORDS = re.compile(r"[^\W_]+(?:[-’'][^\W_]+)*", re.UNICODE)
DIGITS = re.compile(r"\d+(?:[.,]\d+)*")
CUES = {
    "пустая подводка": re.compile(r"\b(?:давайте разбер[её]мся|представьте себе|в данном случае|следует отметить)\b", re.I),
    "обобщение": re.compile(r"\b(?:в конечном итоге|всё изменилось|таким образом|не просто)\b", re.I),
}

def stamp(s):
    minutes, seconds = map(int, s.split(":"))
    return minutes * 60 + seconds

def read(path):
    scenes, vo, warnings, errors = [], [], [], []
    current = None
    fenced = False
    for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.lstrip().startswith(("~" * 3, chr(96) * 3)):
            fenced = not fenced
            continue
        if fenced:
            continue
        match = SCENE.match(line)
        if match:
            name, start, end = match.groups()
            current = (name.upper(), stamp(start), stamp(end), i)
            scenes.append(current)
        elif re.match(r"^##\s+S\d+\s*\|", line, re.I):
            errors.append(f"{i}: bad scene header (use ## S01 | 00:00–02:10)")
        match = VOICE.match(line)
        if not match:
            continue
        role, words = match.groups()
        if not role.strip():
            errors.append(f"{i}: empty role")
        vo.append((i, current[0] if current else None, role.strip(), words))
        for label, cue in CUES.items():
            if cue.search(words):
                warnings.append(f"{i}: {label} — проверить в контексте реплики")
    names = set()
    last = 0
    for name, start, end, i in scenes:
        if name in names:
            errors.append(f"{i}: repeated scene {name}")
        names.add(name)
        if start != last:
            errors.append(f"{i}: {name} has a gap or overlap ({start - last:+d}s)")
        if end <= start:
            errors.append(f"{i}: {name} does not advance")
        last = end
    return scenes, vo, warnings, errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("--before", type=Path, help="optionally compare numeric tokens in VO and role names")
    parser.add_argument("--tempo", type=float, default=140.0, help="rough spoken words per minute")
    parser.add_argument("--target-seconds", type=int)
    args = parser.parse_args()
    if not 60 <= args.tempo <= 300:
        parser.error("--tempo must be between 60 and 300; replace estimates with real audio when available")
    if args.target_seconds is not None and args.target_seconds <= 0:
        parser.error("--target-seconds must be positive")
    try:
        scenes, lines, warnings, errors = read(args.script)
        if args.before:
            _, old, _, _ = read(args.before)
            if not old:
                errors.append("--before file has no VO lines")
            oldnums = Counter(n for _, _, _, t in old for n in DIGITS.findall(t))
            newnums = Counter(n for _, _, _, t in lines for n in DIGITS.findall(t))
            if oldnums != newnums:
                warnings.append(f"numeric tokens changed: removed={dict(oldnums-newnums)}, added={dict(newnums-oldnums)}; verify by meaning")
            if {r for _, _, r, _ in old} != {r for _, _, r, _ in lines}:
                warnings.append("speaker set changed; verify this was intended")
    except (OSError, UnicodeError) as err:
        parser.error(str(err))
    if not lines:
        errors.append("no VO [Role]: lines; a beat sheet is not a full voice script and must be reviewed separately")
    if scenes and any(n is None for _, n, _, _ in lines):
        warnings.append("some VO is before the first timed scene")
    by_scene = defaultdict(int)
    by_role = defaultdict(int)
    for _, n, role, t in lines:
        count = len(WORDS.findall(t))
        by_scene[n] += count
        by_role[role] += count
    total = sum(by_role.values())
    print(f"VO: {total} words, ~{total*60/args.tempo:.1f}s at {args.tempo:g} wpm (not measured)")
    print("Roles:", ", ".join(f"{r}: {w}" for r, w in by_role.items()) or "none")
    if scenes:
        print(f"Timeline: {scenes[-1][2]}s, {len(scenes)} scene(s).")
        for name, start, end, i in scenes:
            approx = by_scene[name]*60/args.tempo
            if approx > end-start+0.5:
                warnings.append(f"{i}: {name} estimated VO {approx:.1f}s > scene {end-start}s; read aloud or adjust")
    if args.target_seconds is not None:
        if not scenes:
            errors.append("--target-seconds requires timed scene headers")
        elif scenes[-1][2] != args.target_seconds:
            errors.append(f"timeline is {scenes[-1][2]}s, target is {args.target_seconds}s")
    for x in warnings:
        print("CHECK:", x)
    for x in errors:
        print("ERROR:", x, file=sys.stderr)
    print("Does not check facts, naturalness, acting, pauses, or finished runtime.")
    return 2 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
