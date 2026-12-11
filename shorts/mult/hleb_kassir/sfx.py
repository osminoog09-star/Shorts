"""Procedural SFX bed for «Зашёл за хлебом» (no music, no voice). Usage: python sfx.py out.wav"""
import sys, wave
import numpy as np

SR, DUR = 48000, 22.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
mix = np.zeros(N)


def env(n, a=0.004, r=0.05):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e


def put(t, sig, gain=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: mix[i:j] += sig[: j - i] * gain


def tone(f, d, shape='sine'):
    tt = np.arange(int(d * SR)) / SR
    s = np.sin(2 * np.pi * f * tt) if shape == 'sine' else np.sign(np.sin(2 * np.pi * f * tt)) * 0.6
    return s * env(len(s), 0.003, min(0.03, d / 3))


def noise(d, lp=0.0):
    s = rng.standard_normal(int(d * SR))
    if lp:
        out = np.empty_like(s); acc = 0.0
        for k in range(len(s)):
            acc += lp * (s[k] - acc); out[k] = acc
        s = out / (np.abs(out).max() + 1e-9)
    return s


def beep():          # scanner OK beep
    return tone(2350, 0.09) * 0.5 + tone(4700, 0.09) * 0.08


def error_beep():    # scanner refuses
    return np.concatenate([tone(330, 0.16, 'sq'), np.zeros(int(0.06 * SR)), tone(260, 0.22, 'sq')]) * 0.32


def click():
    c = noise(0.012) * env(int(0.012 * SR), 0.0005, 0.008)
    t2 = tone(1600, 0.02) * 0.15; t2[:len(c)] += c * 0.5
    return t2


def step(soft=1.0):
    d = 0.09; s = noise(d, 0.08) * np.exp(-np.arange(int(d * SR)) / (0.02 * SR))
    return s * 0.35 * soft


# ambience: low fridge hum + air
tt = np.arange(N) / SR
amb = 0.012 * np.sin(2 * np.pi * 50 * tt) + 0.008 * np.sin(2 * np.pi * 100 * tt + 0.3)
air = noise(DUR, 0.02) * 0.02
mix += amb + air

put(0.12, error_beep(), 0.9)
put(2.33, click()); put(2.42, tone(880, 0.08) * 0.25); put(2.52, tone(660, 0.1) * 0.22)
for k in range(3): put(4.75 + k * 0.17, step(0.9)); put(4.97 + k * 0.17, step(0.7))
put(7.08, click()); put(7.18, error_beep(), 0.7)
# printer motor 7.6..9.6 with line-feed ticks
d = 2.0; m = np.arange(int(d * SR)) / SR
motor = (0.18 * np.sign(np.sin(2 * np.pi * 118 * m)) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * m)) + 0.25 * noise(d, 0.35)) * env(len(m), 0.03, 0.08)
put(7.6, motor * 0.55)
for k in range(28): put(7.62 + k * 0.07, click(), 0.25)
# paper pull / rustle
put(9.35, noise(0.75, 0.5) * env(int(0.75 * SR), 0.05, 0.3) * 0.18)
# whoosh into the insert + thump on «СТАЖЁР»
w = noise(0.35, 0.15) * np.hanning(int(0.35 * SR)); put(11.0, w * 0.35)
thump = tone(70, 0.25) * np.exp(-np.arange(int(0.25 * SR)) / (0.06 * SR)); put(11.45, thump * 0.9); put(11.45, noise(0.06, 0.3) * 0.2)
# DEN scanning other people's goods
for k in range(4): put(13.05 + k * 0.7, beep())
# cashier steps in
for k in range(7): put(15.25 + k * 0.19, step(1.0 if k % 2 else 0.8))
# baton lands on the scanner + beep
put(17.55, noise(0.07, 0.12) * np.exp(-np.arange(int(0.07 * SR)) / (0.015 * SR)) * 0.4)
put(17.65, beep())

mix = mix / max(1e-9, np.abs(mix).max()) * 0.7
st = (np.stack([mix, mix], 1) * 32767).astype('<i2')
with wave.open(sys.argv[1], 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(st.tobytes())
print('ok', sys.argv[1])
