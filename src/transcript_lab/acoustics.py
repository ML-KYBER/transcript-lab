import argparse
import os

import numpy as np

from .passes import SR, inside, read_wav, ts, window


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Print energy, pitch and the leading voice per 20 ms, for "
                                 "syllables, overlaps and gaps.")
    ap.add_argument("work")
    ap.add_argument("span", help="mm:ss.s-mm:ss.s")
    ap.add_argument("--step", type=float, default=0.02)
    a = ap.parse_args(argv)
    y = read_wav(a.work) * 32768.0
    lo, hi = inside(window(a.span), len(y) / SR)
    fz = os.path.join(a.work, "speaker_frames.npz")
    Z = np.load(fz) if os.path.exists(fz) else None
    if Z is not None and not np.all(np.isnan(Z["f0"][int(lo * 100):int(hi * 100)])):
        f0 = Z["f0"]
    else:
        import librosa
        f0 = np.full(int(hi * 100) + 10, np.nan)
        p, _, _ = librosa.pyin(y[int(lo * SR):int(hi * SR)] / 32768.0, fmin=60, fmax=350, sr=SR, frame_length=1024, hop_length=160)
        f0[int(lo * 100):int(lo * 100) + len(p)] = p
    spk = list(Z["names"]) if Z is not None else []
    digits = 2 if a.step >= 0.01 else 3
    print(f"{'time':{digits + 6}s} {'rms':>6s} {'pitch':>5s}  {'voice':16s} energy")
    for t in np.arange(lo, hi, a.step):
        seg = y[int(t * SR):int((t + a.step) * SR)]
        r = float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0
        fr = f0[int(t * 100):int((t + a.step) * 100) + 1]
        fr = fr[~np.isnan(fr)]
        voice = ""
        if spk:
            L = Z["L"][:, int(t * 100):int((t + a.step) * 100) + 1].mean(1)
            o = np.argsort(-L)
            voice = f"{spk[o[0]][:10]} {L[o[0]] - L[o[1]]:+5.1f}" if len(spk) > 1 else spk[0][:10]
        print(f"{ts(t, digits)} {r:6.0f} {np.median(fr) if len(fr) else 0:5.0f}  {voice:16s} {'#' * min(60, int(r / 120))}")
    print("rms 0 is digital silence (a noise gate): the recording holds nothing there.")


if __name__ == "__main__":
    main()
