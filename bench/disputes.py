import json
import time

import numpy as np
from run import CANDIDATES
from text import bare, calls, heard, said, text_of, tokens

from transcript_lab.compare import bound, disputed
from transcript_lab.passes import ORDER, SR, align, norm, read_wav, require_mlx
from transcript_lab.score import qwen_pass, whisper_pass

BEFORE, AFTER, LONGEST = 7, 5, 8


def fits(want, part):
    return any(want[i:i + len(part)] == part for i in range(len(want) - len(part) + 1))


def disputes(folder):
    raw = {n: heard(folder, n) for n in ORDER}
    lined = {n: [{"n": t, "k": k} for k, w in enumerate(raw[n]) for t in norm(w["w"])] for n in ORDER}
    first, *others = ORDER
    ref, words, want = lined[first], raw[first], tokens(text_of(said(folder)))
    ops = {n: align(ref, lined[n]) for n in others}
    out = []
    for s, e in disputed(ops, others, len(ref)):
        if s == len(ref):
            continue
        a, b = ref[max(0, s - BEFORE)]["k"], ref[min(len(ref), e + AFTER) - 1]["k"] + 1
        x = ref[s]["k"]
        y = ref[e - 1]["k"] + 1 if e > s else x
        before, after, wordings, heard_by = text_of(words[a:x]), text_of(words[y:b]), {}, {}
        for n in ORDER:
            lo, hi = (s, e) if n == first else (bound(ops[n], s, "s"), bound(ops[n], e, "e"))
            text = " ".join(bare(raw[n][k]["w"]) for k in sorted({t["k"] for t in lined[n][lo:hi]}))
            wordings.setdefault(" ".join(tokens(text)), f"{before} {text} {after}".replace("  ", " ").strip())
            heard_by.setdefault(" ".join(tokens(text)), []).append(n)
        right = [k for k in wordings if fits(want, tokens(before)[-3:] + k.split() + tokens(after)[:3])]
        start, end = max(0, words[a]["s"] - 0.1), words[b - 1]["e"] + 0.15
        if len(wordings) > 1 and len(right) == 1 and max(len(k.split()) for k in wordings) <= LONGEST and end - start < 30:
            out.append({"id": f"{folder.name}-{s}", "start": round(start, 2), "end": round(end, 2),
                        "prompt": text_of(words[max(0, a - 25):a]), "candidates": list(wordings.values()),
                        "heard_by": list(heard_by.values()), "right": wordings[right[0]], "scores": {}})
    return out


def main():
    require_mlx()
    folders = calls()
    jobs, sound, at = {f: disputes(f) for f in folders}, [], 0
    for f, items in jobs.items():
        sound.append(read_wav(f))
        for j in items:
            j.update(start=j["start"] + at, end=j["end"] + at)
        at += len(sound[-1]) / SR
    everything, audio = sum(jobs.values(), []), np.concatenate(sound)
    print(f"{len(everything)} disputes where one wording is what was said", flush=True)
    for name, judge in (("wv3", whisper_pass), ("wtu", whisper_pass), ("qw3", qwen_pass)):
        t0, res = time.time(), {j["id"]: {"free": {}, "scores": {}} for j in everything}
        judge(CANDIDATES[name], audio, everything, "en", res, False)
        for j in everything:
            [j["scores"][name]] = res[j["id"]]["scores"].values()
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)
    for folder, items in jobs.items():
        (folder / "disputes.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
