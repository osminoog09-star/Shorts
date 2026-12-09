"""Сведение «Османы на карте»: голос E по таймлайну + музыка главами (Kevin MacLeod, CC BY 4.0) + эффекты кодом.

python -I longform/map_ottoman/mix.py <film_dir> <voice_audio_dir> <music_dir>
Пишет <film_dir>/audio/mix.wav (48 кГц стерео) и audio/mix_report.json.
Музыка: RMS музыки / RMS голоса на речи = 0.10 (AGENTS §4), плавный вход/выход, без пампинга.
"""
import json, sys, subprocess
from pathlib import Path
import numpy as np

SR = 48000
film, vdir, mdir = map(Path, sys.argv[1:4])
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/2d-video-plugin/skills/make-2d-video/kit/audio'))
import sfx as SFX  # noqa: E402

cues = json.loads((film / 'audio/cues.json').read_text(encoding='utf-8'))
DUR = cues['dur']; N = int(DUR * SR) + SR


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def place(buf, x, t, gain=1.0):
    i = int(t * SR); j = min(len(buf), i + len(x))
    if j > i >= 0: buf[i:j] += x[:j - i] * gain


def db(v): return 10 ** (v / 20)


# голос
voice = np.zeros((N, 2), np.float32); speech = np.zeros(N, bool)
for ln in cues['lines']:
    w = vdir / f"{ln['id']}.wav"
    if not w.exists():
        if '--partial' in sys.argv: continue
        sys.exit(f'нет файла голоса {w}')
    x = load(w); place(voice, x, ln['t0']); speech[int(ln['t0'] * SR):int(ln['t0'] * SR) + len(x)] = True
v_rms = float(np.sqrt(np.mean(voice[speech] ** 2)))

# музыка по главам: [start, end, track, offset]
sc = {s['name']: s for s in cues['scenes']}
PLAN = [(0.0, sc['Глава 1']['t1'], 'Echoes of Time v2', 0.0),
        (sc['Глава 2']['t0'], sc['Глава 2']['t1'], 'Gathering Darkness', 0.0),
        (sc['Глава 3']['t0'], DUR, 'Lightless Dawn', 0.0)]
music = np.zeros((N, 2), np.float32); XF = 3.0
for a, b, name, off in PLAN:
    x = load(mdir / f'{name}.mp3')[int(off * SR):]
    need = int((b - a + XF) * SR)
    while len(x) < need: x = np.concatenate([x, x])
    x = x[:need]
    env = np.ones(len(x), np.float32); k = int(XF * SR)
    env[:k] = np.linspace(0, 1, k) ** .5 if a > 0 else np.linspace(0, 1, k)
    env[-k:] *= np.linspace(1, 0, k) ** .5
    seg = x * env[:, None]
    seg *= v_rms * 0.10 / (np.sqrt(np.mean(seg[k:-k] ** 2)) + 1e-9)
    place(music, seg, max(0, a - XF / 2))
# конец: музыка чуть громче после последней фразы (там речи нет) и плавно гаснет
end_t = cues['lines'][-1]['t1']
tail = np.ones(N, np.float32); i0 = int(end_t * SR); i1 = int(min(DUR, end_t + 1.5) * SR)
tail[i0:i1] = np.linspace(1, 2.0, i1 - i0); tail[i1:] = 2.0
fo = int(3 * SR); tail[int(DUR * SR) - fo:int(DUR * SR)] *= np.linspace(1, 0, fo); tail[int(DUR * SR):] = 0
music *= tail[:, None]

# эффекты кодом
fx = np.zeros((N, 2), np.float32); used = {}
GAIN = {'sw': -14, 'title': -12, 'pin': -24, 'arrow': -24, 'pic': -22, 'route': -22}
for i, c in enumerate(cues['cues']):
    k, t = c['k'], c['t']
    if k == 'sw':
        place(fx, SFX.make('hit', seed=40 + i), t + .3, db(GAIN[k])); place(fx, SFX.make('impact', seed=60 + i), t + .3, db(GAIN[k] - 6))
    elif k == 'title':
        place(fx, SFX.make('whoosh', seed=7, dur=1.0), t - .2, db(GAIN[k])); place(fx, SFX.make('stinger', seed=16), t + .5, db(GAIN[k] - 4))
    elif k == 'pin':
        place(fx, SFX.make('pop', seed=11 + i % 5), t, db(GAIN[k]))
    elif k in ('arrow', 'route'):
        place(fx, SFX.make('swish', seed=2 + i % 7, dur=.5), t + .1, db(GAIN[k]))
    elif k == 'pic':
        place(fx, SFX.make('whoosh', seed=3 + i % 4, dur=.8), t - .1, db(GAIN[k]))
    elif k == 'const' and c['stage'] == 'guns':
        for n in range(4): place(fx, SFX.make('thunder', seed=27 + n, dur=2.5), t + 1.0 + n * 1.4, db(-20))
    elif k == 'const' and c['stage'] == 'fall':
        place(fx, SFX.make('impact', seed=99), t + .2, db(-12))
    used[k] = used.get(k, 0) + 1

mix = voice + music + fx
mix = mix[:int(DUR * SR)]
pk = float(np.max(np.abs(mix)))
if pk > .97: mix *= .97 / pk
out = film / 'audio/mix_raw.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', str(out)], input=mix.astype(np.float32).tobytes(), check=True)
# громкость −14 LUFS, true peak −1 dBTP (двухпроходный loudnorm)
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(out), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
js = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
      f":measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out), '-af', af, '-ar', str(SR), str(film / 'audio/mix.wav')], check=True)
m_rms = float(np.sqrt(np.mean(music[:int(DUR * SR)][speech[:int(DUR * SR)]] ** 2)))
rep = {'dur': DUR, 'voice_rms': v_rms, 'music_to_voice_rms_on_speech': round(m_rms / v_rms, 3), 'fx': used,
       'music': [p[2] for p in PLAN], 'input_lufs': js['input_i']}
(film / 'audio/mix_report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
print(rep)
