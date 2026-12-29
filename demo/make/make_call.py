import argparse
import hashlib
import json
import os
import subprocess
import wave

import numpy as np
from scipy import signal
from script import CALL, CAST, TITLE

SR = 24000
SLUG = "lumavik-q3-2026"
HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)
LEAD_IN = 1.2
THRESHOLD_DB = -46.0
HOLD = 0.22
ATTACK = 0.01
FRAME = 0.005


def gain(db):
    return 10 ** (db / 20)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def jitter(key, lo, hi):
    h = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return lo + (hi - lo) * h


class Voices:
    def __init__(self, models, cache):
        self.models, self.cache, self.engine = models, cache, None
        os.makedirs(cache, exist_ok=True)

    def say(self, text, voice, speed):
        key = hashlib.sha256(f"{voice}|{speed}|{text}".encode()).hexdigest()[:20]
        path = os.path.join(self.cache, key + ".npy")
        if os.path.exists(path):
            return np.load(path)
        if self.engine is None:
            from kokoro_onnx import Kokoro
            self.engine = Kokoro(os.path.join(self.models, "kokoro-v1.0.onnx"), os.path.join(self.models, "voices-v1.0.bin"))
        audio, sr = self.engine.create(text, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
        if sr != SR:
            raise SystemExit(f"the speech model answered at {sr} Hz, expected {SR}")
        audio = audio.astype(np.float32)
        np.save(path, audio)
        return audio


def levelled(x, target_db):
    active = x[np.abs(x) > gain(-45)]
    return x * (gain(target_db) / (rms(active) or 1.0))


def room(x, rt60=0.30, wet=0.12):
    rng = np.random.default_rng(7)
    n = int(SR * rt60 * 1.5)
    ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / (SR * rt60))
    ir[: int(SR * 0.004)] = 0
    ir /= np.sqrt(np.sum(np.square(ir)))
    out = np.zeros(len(x) + n, np.float64)
    out[: len(x)] += x
    tail = signal.fftconvolve(x, ir)
    out[: len(tail)] += wet * tail
    sos = signal.butter(2, 70, "highpass", fs=SR, output="sos")
    return signal.sosfilt(sos, out).astype(np.float32)


def phone(x):
    y = signal.resample_poly(x, 1, 3)
    sos = signal.butter(4, [300, 3400], "bandpass", fs=SR // 3, output="sos")
    y = signal.sosfilt(sos, y)
    peak = np.abs(y).max() or 1.0
    y = np.clip(y / peak * 0.9, -1, 1)
    mu = 255.0
    c = np.sign(y) * np.log1p(mu * np.abs(y)) / np.log1p(mu)
    c = np.round(c * 127) / 127
    y = np.sign(c) * np.expm1(np.abs(c) * np.log1p(mu)) / mu
    return (signal.resample_poly(y, 3, 1) * peak / 0.9).astype(np.float32)


def first_syllable(x):
    w = int(SR * 0.005)
    env = np.sqrt(np.convolve(np.square(x), np.ones(w) / w, mode="same"))
    onset = int(np.argmax(env > 0.1 * env.max()))
    lo, hi = onset + int(SR * 0.06), onset + int(SR * 0.32)
    return lo + int(np.argmin(env[lo:hi]))


def pink(n, rng):
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[1:] /= np.sqrt(f[1:])
    spec[0] = 0
    y = np.fft.irfft(spec, n)
    return (y / (rms(y) or 1.0)).astype(np.float32)


def place(voices):
    clips, t_end, first = [], LEAD_IN, True
    for ti, turn in enumerate(CALL):
        who = CAST[turn["who"]]
        for li, ln in enumerate(turn["lines"]):
            dry = voices.say(ln["say"], who["voice"], who["speed"])
            dry = levelled(dry, -23.0 + turn.get("level", 0.0) + (-2.0 if who["line"] == "phone" else 0.0))
            soft = 0
            if ln.get("gate"):
                soft = first_syllable(dry)
                dry = dry.copy()
                dry[:soft] *= gain(-34.0)
            wet = phone(dry) if who["line"] == "phone" else room(dry)
            if first:
                start = t_end
            elif li == 0 and "over" in turn:
                start = t_end - turn["over"]
            elif li == 0:
                start = t_end + turn.get("gap", jitter(f"turn{ti}", 0.55, 0.95))
            else:
                start = t_end + ln.get("gap", jitter(f"line{ti}.{li}", 0.22, 0.42))
            first = False
            clips.append({"turn": ti, "who": turn["who"], "start": start, "end": start + len(dry) / SR, "audio": wet,
                          "soft": soft / SR, "line": ln, "over": turn.get("over", 0.0) if li == 0 else 0.0})
            t_end = max(t_end, start + len(dry) / SR)
    return clips, t_end + 1.0


def beds(clips, total, rng):
    n = int(total * SR)
    bed = pink(n, rng) * gain(-62.0)
    hiss = np.zeros(n, np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    sos = signal.butter(2, [300, 3400], "bandpass", fs=SR, output="sos")
    noise = signal.sosfilt(sos, noise)
    noise *= gain(-53.0) / (rms(noise) or 1.0)
    for c in clips:
        if CAST[c["who"]]["line"] == "phone":
            a, b = max(0, int((c["start"] - 0.4) * SR)), min(n, int((c["end"] + 0.6) * SR))
            hiss[a:b] = noise[a:b]
    return bed + hiss


def gate(mix, forced):
    step = int(SR * FRAME)
    frames = len(mix) // step
    w = int(SR * 0.02)
    env = np.sqrt(np.convolve(np.square(mix), np.ones(w) / w, mode="same"))
    loud = env[: frames * step].reshape(frames, step).max(1) > gain(THRESHOLD_DB)
    for a, b in forced:
        loud[int(a / FRAME):int(b / FRAME) + 1] = False
    is_open, mask = False, np.zeros(frames, bool)
    above = quiet = 0
    for i in range(frames):
        if loud[i]:
            above += 1
            quiet = 0
            if not is_open and above * FRAME >= ATTACK:
                is_open = True
        else:
            above = 0
            quiet += 1
            if is_open and quiet * FRAME >= HOLD:
                is_open = False
        mask[i] = is_open
    for a, b in forced:
        mask[int(a / FRAME):int(b / FRAME) + 1] = False
    m = np.repeat(mask.astype(np.float32), step)
    m = np.concatenate([m, np.zeros(len(mix) - len(m), np.float32)])
    ramp = int(SR * 0.001)
    m = np.minimum(m, np.convolve(m, np.ones(ramp) / ramp, mode="same"))
    closed = []
    i = 0
    while i < frames:
        if not mask[i]:
            j = i
            while j < frames and not mask[j]:
                j += 1
            closed.append((round(i * FRAME, 3), round(j * FRAME, 3)))
            i = j
        else:
            i += 1
    return mix * m, closed


def write_key(path, field):
    out, last = [], None
    for turn in CALL:
        paras, cur = [], []
        for ln in turn["lines"]:
            text = ln[field]
            if text is None:
                continue
            if ln.get("para") and cur:
                paras.append(" ".join(cur))
                cur = []
            cur.append(text)
        if cur:
            paras.append(" ".join(cur))
        if not paras:
            continue
        name = CAST[turn["who"]]["name"]
        if name == last:
            out[-1] += "\n\n" + "\n\n".join(paras)
        else:
            out.append(f"# {name}\n" + "\n\n".join(paras))
        last = name
    open(path, "w", encoding="utf8").write("\n\n".join(out) + "\n")


def main():
    ap = argparse.ArgumentParser(description="Make the demo call: synthetic voices, a room, two phone lines, "
                                 "a noise gate and the planted traps.")
    ap.add_argument("models", help="folder with kokoro-v1.0.onnx and voices-v1.0.bin")
    ap.add_argument("--cache", default=os.path.join(HERE, ".cache"), help="where the synthesized lines are kept")
    a = ap.parse_args()
    voices = Voices(a.models, a.cache)
    clips, total = place(voices)
    n = int(total * SR)
    mix = np.zeros(n + SR, np.float32)
    for c in clips:
        i = int(c["start"] * SR)
        mix[i:i + len(c["audio"])] += c["audio"]
    mix = mix[:n] + beds(clips, total, np.random.default_rng(11))
    forced = []
    for k, c in enumerate(clips):
        if c["line"].get("gate"):
            forced.append((clips[k - 1]["end"] + 0.05, c["start"] + c["soft"]))
    mix, closed = gate(mix, forced)
    mix *= gain(-1.5) / np.abs(mix).max()
    os.makedirs(os.path.join(DEMO, "call"), exist_ok=True)
    os.makedirs(os.path.join(DEMO, "key"), exist_ok=True)
    wav = os.path.join(a.cache, SLUG + ".wav")
    with wave.open(wav, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    mp3 = os.path.join(DEMO, "call", SLUG + ".mp3")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav, "-ac", "2", "-ar", "44100",
                    "-c:a", "libmp3lame", "-b:a", "128k", "-map_metadata", "-1", "-fflags", "+bitexact",
                    "-flags:a", "+bitexact", "-id3v2_version", "0", mp3], check=True)
    lines = []
    for c in clips:
        ln = c["line"]
        lines.append({"turn": c["turn"], "who": c["who"], "name": CAST[c["who"]]["name"], "start": round(c["start"], 3),
                      "end": round(c["end"], 3), "spoken": ln["spoken"], "clean": ln["clean"],
                      **({"trap": ln["trap"]} if ln.get("trap") else {}),
                      **({"overlap": round(c["over"], 3)} if c["over"] else {}),
                      **({"join": True} if ln.get("join") else {})})
    timeline = {"title": TITLE, "duration": round(total, 3),
                "cast": {k: {x: v[x] for x in ("name", "role", "line")} for k, v in CAST.items()},
                "lines": lines, "planted_gate": [[round(a0, 3), round(b0, 3)] for a0, b0 in forced],
                "gate": {"threshold_db": THRESHOLD_DB, "hold": HOLD, "attack": ATTACK, "closed": closed}}
    json.dump(timeline, open(os.path.join(DEMO, "key", "timeline.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    write_key(os.path.join(DEMO, "key", "spoken.txt"), "spoken")
    write_key(os.path.join(DEMO, "key", "clean.txt"), "clean")
    words = sum(len(ln["spoken"].split()) for t in CALL for ln in t["lines"])
    print(f"{len(clips)} lines, {words} words, {total / 60:.2f} min -> {mp3}")
    print(f"gate closed {len(closed)} times, planted span {forced}")


if __name__ == "__main__":
    main()
