"""Station 4: candidate moments. Whisper words + loudness peaks + (optional) chat bursts.
python moments.py video.mp4 out_dir [--chat chat.json] [--lang en] [--count 24]
chat.json: [{"t": seconds, "user": "name", "text": "..."}]. Writes words.json and candidates.json (with the spoken text, for the agent to judge)."""
import argparse, json, subprocess
from pathlib import Path
import numpy as np

SR = 16000


def audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def words(samples, lang):
    from faster_whisper import WhisperModel
    try:
        model = WhisperModel("small", device="cuda", compute_type="int8_float16")
        list(model.transcribe(np.zeros(SR, np.float32))[0])
    except Exception:
        model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(samples, language=lang, word_timestamps=True, vad_filter=True, beam_size=1)
    return [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]


def robust_z(x, half=150):
    out = np.zeros_like(x)
    for i in range(len(x)):
        win = x[max(0, i - half):i + half]
        med = np.median(win)
        out[i] = (x[i] - med) / (1.4826 * np.median(np.abs(win - med)) + 1e-6)
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("video"); a.add_argument("out"); a.add_argument("--chat"); a.add_argument("--lang", default="en"); a.add_argument("--count", type=int, default=24)
    a = a.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    x = audio(a.video)
    wf = out / "words.json"
    W = json.loads(wf.read_text(encoding="utf-8")) if wf.exists() else words(x, a.lang)
    wf.write_text(json.dumps(W, ensure_ascii=False), encoding="utf-8")
    n = len(x) // SR
    rms = np.array([np.sqrt(np.mean(x[i * SR:(i + 1) * SR] ** 2)) for i in range(n)])
    loud = robust_z(20 * np.log10(rms + 1e-5))
    rate = np.zeros(n)
    for w in W:
        if int(w["s"]) < n: rate[int(w["s"])] += 1
    total = np.clip(loud, 0, 6) + 0.35 * np.clip(robust_z(np.convolve(rate, np.ones(5) / 5, "same")), 0, 4)
    chat_z = np.zeros(n)
    if a.chat:
        users = [set() for _ in range(n)]
        for m in json.loads(Path(a.chat).read_text(encoding="utf-8")):
            if 0 <= int(m["t"]) < n: users[int(m["t"])].add(m["user"])
        uniq = np.array([len(set().union(*users[max(0, i - 4):i + 1])) for i in range(n)], float)
        chat_z = np.clip(robust_z(uniq), 0, 8)
        total += np.roll(chat_z, -5)  # chat answers about 5 s late
    total = np.convolve(total, np.ones(3) / 3, "same")
    taken, cands = [], []
    for i in np.argsort(-total):
        if len(cands) >= a.count: break
        if i < 30 or any(abs(i - j) < 75 for j in taken): continue
        taken.append(i)
        lo, hi = max(0, i - 45), min(n, i + 20)
        cands.append({"peak": int(i), "score": round(float(total[i]), 2), "loud_z": round(float(loud[i]), 2), "chat_z": round(float(chat_z[i]), 2), "window": [int(lo), int(hi)],
                      "text": " ".join(f"[{w['s']:.0f}]{w['w']}" if k % 12 == 0 else w["w"] for k, w in enumerate(w for w in W if lo <= w["s"] <= hi))})
    (out / "candidates.json").write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{n / 60:.0f} min, {len(W)} words, {len(cands)} candidates")


if __name__ == "__main__":
    main()
