import argparse
import json
import os
import re
import sys
from itertools import pairwise

import numpy as np

from .passes import SR, inside, names, read_wav, require_mlx, ts, window
from .voices import frame_scores

HOP = 160
FPS = SR // HOP
STRONG = 4
CERTAIN = 8


def features(y):
    import librosa
    mf = librosa.feature.mfcc(y=y, sr=SR, n_mfcc=20, n_fft=400, hop_length=HOP, n_mels=40)
    X = np.vstack([mf[1:], librosa.feature.delta(mf)[1:]]).T
    rms = librosa.feature.rms(y=y, frame_length=400, hop_length=HOP)[0]
    n = min(len(X), len(rms))
    X, rms = X[:n], rms[:n]
    voiced = rms > np.percentile(rms, 35)
    X = (X - X[voiced].mean(0)) / (X[voiced].std(0) + 1e-6)
    return X, voiced


def parse_speakers(specs):
    spk, regs = [], []
    for s in specs:
        name, eq, spans = s.partition("=")
        if not eq:
            sys.exit(f"'{s}' has no stretch: write it as Name=mm:ss-mm:ss")
        spk.append(name.strip())
        regs.append([window(x) for x in spans.split(",")])
    return spk, regs


def voice_scores(X, voiced, regs):
    from sklearn.mixture import GaussianMixture
    n = len(X)
    L = np.zeros((len(regs), n), np.float32)
    for k, rr in enumerate(regs):
        idx = np.zeros(n, bool)
        for s0, s1 in rr:
            idx[int(s0 * FPS):int(s1 * FPS)] = True
        F = X[idx & voiced]
        gm = GaussianMixture(min(32, max(2, len(F) // 400)), covariance_type="diag", random_state=0, max_iter=200).fit(F)
        L[k] = gm.score_samples(X)
    return L


def pitch_track(y, n, skip):
    f0 = np.full(n, np.nan)
    if not skip:
        import librosa
        p, _, _ = librosa.pyin(y, fmin=60, fmax=350, sr=SR, frame_length=1024, hop_length=HOP)
        f0[:min(n, len(p))] = p[:n]
    return f0


def median_pitches(f0, regs):
    med = []
    for rr in regs:
        v = np.concatenate([f0[int(s0 * FPS):int(s1 * FPS)] for s0, s1 in rr])
        v = v[~np.isnan(v)]
        med.append(float(np.median(v)) if len(v) else None)
    return med


def pitch_separates(med):
    known = sorted(m for m in med if m)
    return len(med) > 1 and len(known) == len(med) and all(hi / lo >= 1.25 for lo, hi in pairwise(known))


def label_words(ws, L, voiced, f0, med, pitch_ok):
    lab, marg, wf0 = [], [], []
    for w in ws:
        i0 = int(w["s"] * FPS)
        i1 = max(min(int(w["e"] * FPS), i0 + 45), i0 + 1)
        vv = voiced[i0:i1]
        seg = f0[i0:i1]
        seg = seg[~np.isnan(seg)]
        wf0.append(float(np.median(seg)) if len(seg) else None)
        if vv.sum() < 3:
            lab.append(-1)
            marg.append(0.0)
            continue
        m = L[:, i0:i1][:, vv].mean(1)
        order = np.argsort(-m)
        best = int(order[0])
        gap = float(m[order[0]] - m[order[1]]) if len(L) > 1 else 99.0
        if pitch_ok and len(seg) >= 3:
            d = np.abs(np.log(wf0[-1] / np.array(med)))
            po = np.argsort(d)
            if int(po[0]) == best and (d[po[1]] - d[po[0]]) / np.log(1.25) >= 1:
                gap = max(gap, 4.0)
        lab.append(best)
        marg.append(gap)
    return lab, marg, wf0


def smooth(ws, lab, marg):
    strong = [g >= STRONG for g in marg]
    sm = list(lab)
    i = 0
    while i < len(ws):
        if strong[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(ws) and not strong[j + 1]:
            j += 1
        left = sm[i - 1] if i > 0 else None
        right = lab[j + 1] if j + 1 < len(ws) else None
        if left is None or right is None or left == right:
            fill = left if left is not None else right
            for k in range(i, j + 1):
                sm[k] = fill if fill is not None else max(lab[k], 0)
        else:
            gaps = [ws[k]["s"] - ws[k - 1]["e"] for k in range(i, j + 2)]
            cut = i + int(np.argmax(gaps))
            for k in range(i, j + 1):
                sm[k] = left if k < cut else right
        i = j + 1
    return sm


def runs_of(ws, labels):
    out = []
    for i, w in enumerate(ws):
        if not out or out[-1]["sp"] != labels[i]:
            out.append({"sp": labels[i], "i0": i, "s": w["s"]})
        out[-1]["i1"] = i
        out[-1]["e"] = w["e"]
    return out


def absorb_blips(ws, sm, marg):
    changed = True
    while changed:
        changed = False
        T = runs_of(ws, sm)
        for k in range(1, len(T) - 1):
            t = T[k]
            if T[k - 1]["sp"] == T[k + 1]["sp"] != t["sp"] and t["i1"] - t["i0"] < 2:
                if min(marg[t["i0"]:t["i1"] + 1]) < CERTAIN:
                    for j in range(t["i0"], t["i1"] + 1):
                        sm[j] = T[k - 1]["sp"]
                    changed = True
    return sm


def print_turns(ws, turns, spk, wf0, ref):
    print(f"\n{len(turns)} turns (reference pass {ref}):")
    for t in turns:
        txt = " ".join(ws[j]["raw"] for j in range(t["i0"], t["i1"] + 1))
        f = [wf0[j] for j in range(t["i0"], t["i1"] + 1) if wf0[j]]
        head = txt if len(txt) <= 130 else txt[:80] + " ... " + txt[-45:]
        pitch = f" {np.median(f):4.0f}Hz" if f else ""
        print(f"{spk[t['sp']][:16]:16s} {ts(t['s'])}-{ts(t['e'])} {t['i1'] - t['i0'] + 1:5d}w{pitch} | {head}")


def runs(on):
    edges = np.flatnonzero(np.diff(np.r_[0, on.astype(np.int8), 0]))
    return zip(edges[::2].tolist(), edges[1::2].tolist(), strict=True)


def other_voices(turns, L, voiced, marked, shortest=0.25):
    if marked:
        box = np.ones(30) / 30
        L = np.array([np.convolve(np.where(voiced, x, 0), box, mode="same") for x in L])
        clear = np.convolve(voiced.astype(float), box, mode="same") > 0.5
    for t in turns:
        a, b = int(t["s"] * FPS) + 20, int(t["e"] * FPS) - 20
        others = [k for k in range(len(L)) if k != t["sp"]]
        if b <= a or not others:
            continue
        near = L[others, a:b]
        on = (near.max(0) - L[t["sp"], a:b] > STRONG) & clear[a:b] if marked else near.max(0) > 0
        for s, e in runs(on):
            if (e - s) / FPS >= shortest:
                yield t, others[int(near[:, s:e].mean(1).argmax())], (a + s) / FPS, (a + e) / FPS


def print_interjections(ws, turns, spk, L, voiced, marked, shortest):
    print("\nshort stretches where another voice is heard inside a turn (check these):")
    found = list(other_voices(turns, L, voiced, marked, shortest))
    for t, k, s, e in found:
        text = " ".join(w["raw"] for w in ws if s - 0.2 <= w["s"] <= e)
        print(f"  {spk[k][:16]} inside {spk[t['sp']][:16]}: {ts(s)}-{ts(e)} ({e - s:.1f} s) | {text}")
    if not found:
        print("  none")


def end_at_sentences(ws, sm):
    T = runs_of(ws, sm)
    for a, b in pairwise(T):
        cut = b["i0"]
        near = [j for d in (0, 1, -1, 2, -2) for j in [cut + d] if a["i0"] < j <= b["i1"]]
        end = next((j for j in near if re.search(r"[.?!]\W*$", ws[j - 1]["raw"])), cut)
        for j in range(min(cut, end), max(cut, end)):
            sm[j] = b["sp"] if end < cut else a["sp"]
    return sm


def draft_words(work, ref):
    with open(os.path.join(work, f"pass_{ref}.json"), encoding="utf8") as f:
        return [dict(x, raw=x["w"]) for x in json.load(f)["words"]]


def label(ws, L, voiced, f0, med):
    lab, marg, wf0 = label_words(ws, L, voiced, f0, med, pitch_separates(med))
    sm = smooth(ws, lab, marg)
    lab = [x if x >= 0 else sm[k] for k, x in enumerate(lab)]
    return lab, marg, wf0, end_at_sentences(ws, absorb_blips(ws, sm, marg))


def learn(y, specs, no_pitch):
    spk, regs = parse_speakers(specs)
    regs = [[inside(span, len(y) / SR, f"{name}: ") for span in rr] for name, rr in zip(spk, regs, strict=True)]
    X, voiced = features(y)
    for name, rr in zip(spk, regs, strict=True):
        if sum(int(voiced[int(s0 * FPS):int(s1 * FPS)].sum()) for s0, s1 in rr) < FPS:
            sys.exit(f"{name}: less than a second of speech in the stretches given")
    L = voice_scores(X, voiced, regs)
    f0 = pitch_track(y, len(X), no_pitch)
    med = median_pitches(f0, regs)
    for name, m in zip(spk, med, strict=True):
        print(f"{name}: median pitch {m:.0f} Hz" if m else f"{name}: no pitch")
    print("pitch separates the speakers, used as evidence" if pitch_separates(med)
          else "pitch does not separate the speakers, voice model only")
    return spk, L, voiced, f0, med


def find(ws, y):
    require_mlx()
    L, voiced = frame_scores(y)
    f0, med = np.full(len(voiced), np.nan), [None] * len(L)
    heard = list(dict.fromkeys(label(ws, L, voiced, f0, med)[-1]))
    order = heard + [k for k in range(len(L)) if k not in heard]
    return [f"Speaker {k}" for k in range(1, len(L) + 1)], L[order], voiced, f0, med


def write(work, ref, ws, marked, spk, L, voiced, f0, med):
    lab, marg, wf0, sm = label(ws, L, voiced, f0, med)
    turns = runs_of(ws, sm)
    np.savez_compressed(os.path.join(work, "speaker_frames.npz"), L=L, voiced=voiced, f0=f0, names=np.array(spk))
    out = {"speakers": spk, "ref": ref, "marked": marked,
           "turns": [{"sp": spk[t["sp"]], "s": t["s"], "e": t["e"], "i0": t["i0"], "i1": t["i1"]} for t in turns],
           "words": [{"w": w["raw"], "s": w["s"], "e": w["e"], "raw_sp": spk[lab[i]], "sp": spk[sm[i]],
                      "margin": round(marg[i], 1), "f0": wf0[i] and round(wf0[i])} for i, w in enumerate(ws)]}
    with open(os.path.join(work, "speakers.json"), "w", encoding="utf8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return turns, wf0


def main(argv=None, prog=None):
    from . import worksheet
    ap = argparse.ArgumentParser(prog=prog, description="Label every word with its speaker. The tool finds the speakers "
                                 "itself, or learns their voices from stretches you give. Prints the turns and the short "
                                 "stretches where another voice takes over inside a turn. Writes WORK/speakers.json, and "
                                 "the draft and the worksheet again.")
    ap.add_argument("work")
    ap.add_argument("--speaker", action="append", help='"Name=mm:ss-mm:ss,mm:ss-mm:ss", once per speaker: stretches that are '
                    "certainly theirs. Without it the speakers are called Speaker 1, Speaker 2 and so on")
    ap.add_argument("--ref", default=None, help="the pass whose words are labelled, default the first")
    ap.add_argument("--no-pitch", action="store_true", help="with --speaker: skip the pitch track")
    ap.add_argument("--min", type=float, default=0.25, help="shortest interjection to report, in seconds")
    a = ap.parse_args(argv)
    y = read_wav(a.work)
    marked = learn(y, a.speaker, a.no_pitch) if a.speaker else None
    ref = a.ref or names(a.work)[0]
    ws = draft_words(a.work, ref)
    spk, L, voiced, f0, med = marked or find(ws, y)
    turns, wf0 = write(a.work, ref, ws, bool(marked), spk, L, voiced, f0, med)
    print_turns(ws, turns, spk, wf0, ref)
    print_interjections(ws, turns, spk, L, voiced, bool(marked), a.min)
    worksheet.write(a.work)


if __name__ == "__main__":
    main()
