import re

import numpy as np

from .passes import align, load_all, norm, read_final

KEEP_TIME = {"co2", "pk3"}


def borrow_times(words, start, end, others):
    mine = [{"n": n, "k": k} for k, w in enumerate(words) for n in norm(w["w"])]
    for theirs in others:
        near, found = [t for t in theirs if start - 1 <= t["s"] <= end + 1], {}
        for tag, i1, i2, j1, _ in align(mine, near):
            for d in range(i2 - i1 if tag == "equal" else 0):
                found.setdefault(mine[i1 + d]["k"], []).append(near[j1 + d])
        for k, hits in found.items():
            if "s" not in words[k]:
                words[k].update(s=hits[0]["s"], e=hits[-1]["e"])


def fill_times(words, start, end):
    edges = np.cumsum([0] + [len(w["w"]) + 1 for w in words])
    spots = list(zip(edges, edges[1:] - 1, strict=False))
    known = {0: start, edges[-1] - 1: end}
    for w, (a, b) in zip(words, spots, strict=True):
        if "s" in w:
            known[a], known[b] = w["s"], w["e"]
    at = sorted(known)
    times = np.maximum.accumulate([known[x] for x in at])
    for w, spot in zip(words, spots, strict=True):
        w["s"], w["e"] = (round(float(np.interp(x, at, times)), 3) for x in spot)
    return words


def sentences(words):
    out, cur = [], []
    for k, w in enumerate(words, 1):
        cur.append(w)
        if k == len(words) or re.search(r"[.?!]\W*$", w["w"]):
            out.append({"s": cur[0]["s"], "e": cur[-1]["e"], "text": " ".join(c["w"] for c in cur)})
            cur = []
    return out


def time_words(work, words):
    heard = load_all(work)
    end = max((h[-1]["e"] for h in heard.values() if h), default=0.0)
    borrow_times(words, 0.0, end, [heard[n] for n in sorted(heard, key=lambda n: n not in KEEP_TIME)])
    for w in words:
        w["heard"] = "s" in w
    return fill_times(words, 0.0, end)


def timed(work, final):
    turns = read_final(final)
    return turns, time_words(work, [{"w": w, "turn": t, "para": p} for t, turn in enumerate(turns)
                                    for p, para in enumerate(turn["paras"]) for w in para.split()])
