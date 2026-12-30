import argparse
import json
import os
import sys
from collections import Counter

from .passes import align, given_words, in_digits, load_all, names, platform_words, ts, window


def bound(oc, x, side):
    c = []
    for tag, i1, i2, j1, j2 in oc:
        if not (i1 <= x <= i2):
            continue
        if tag == "equal":
            c.append(j1 + (x - i1))
        elif x == i1:
            c.append(j1)
        elif x == i2:
            c.append(j2)
        else:
            c.append(j1 if side == "s" else j2)
    return min(c) if side == "s" else max(c)


def short(s, n=150):
    return s if len(s) <= n else s[:n] + "..."


def disputed(ops, asr, size):
    mark = [set() for _ in range(size + 1)]
    for n in asr:
        for tag, i1, i2, _, _ in ops[n]:
            if tag != "equal":
                for k in range(i1, max(i2, i1 + 1)):
                    mark[min(k, size)].add(n)
    regions, k = [], 0
    while k <= size:
        if mark[k]:
            s = k
            while k <= size and mark[k]:
                k += 1
            regions.append((s, min(k, size)))
        else:
            k += 1
    return regions


def differing(ref, passes, voters):
    ops = {n: align(ref, words) for n, words in passes.items()}
    for s, e in disputed(ops, voters, len(ref)):
        mine = " ".join(w["n"] for w in ref[s:e])
        heard = {n: " ".join(w["n"] for w in passes[n][bound(oc, s, "s"):len(passes[n]) if e == len(ref) else bound(oc, e, "e")])
                 for n, oc in ops.items()}
        differ = [n for n in voters if in_digits(heard[n]) != in_digits(mine)]
        if differ:
            yield s, e, mine, heard, differ


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="List every region where the passes disagree, with the "
                                 "passes that differ. A name from the --prompt of tlab asr is listed even if only one "
                                 "pass wrote it. Writes WORK/regions.json.")
    ap.add_argument("work")
    ap.add_argument("--ref", default=None, help="the pass the others are aligned to, default the first")
    ap.add_argument("--platform", default=None, help="the platform's .docx, shown as an extra opinion (pl)")
    ap.add_argument("--all", action="store_true", help="also show regions where only one pass, or only the platform, differs")
    ap.add_argument("--span", default=None, help="mm:ss-mm:ss")
    a = ap.parse_args(argv)
    P = load_all(a.work)
    ref_name = a.ref or names(a.work)[0]
    if ref_name not in P:
        sys.exit(f"there is no pass {ref_name}, only {', '.join(P)}")
    ref = P.pop(ref_name)
    if a.platform:
        P["pl"] = platform_words(a.platform)
    voters = [n for n in P if a.all or n != "pl"]
    N, given, shown = len(ref), given_words(a.work), 0
    lo, hi = window(a.span) if a.span else (0, 1e9)
    out, cnt = [], Counter()
    for s, e, mine, heard, differ in differing(ref, P, voters):
        t0 = ref[min(s, N - 1)]["s"]
        r = {"t": round(t0, 2), "ref": mine, "pre": " ".join(w["n"] for w in ref[max(0, s - 4):s]),
             "post": " ".join(w["n"] for w in ref[e:e + 4]), **heard, "differ": differ}
        out.append(r)
        key = "+".join(differ)
        cnt[key] += 1
        named = any(given & set(r[n].split()) - set(mine.split()) for n in differ)
        if not (lo <= t0 < hi) or (len(differ) < 2 and not named and not a.all):
            continue
        shown += 1
        alts = {}
        for n in P:
            alts.setdefault(r[n], []).append(n)
        alt = " | ".join(f"{'/'.join(v)}: {short(k) or '(nothing)'}" for k, v in alts.items() if in_digits(k) != in_digits(mine))
        print(f"{ts(t0)} [{key}] ...{r['pre']} [{short(mine) or '(nothing)'}] {r['post']}...  -> {alt}")
    json.dump({"ref": ref_name, "regions": out}, open(os.path.join(a.work, "regions.json"), "w", encoding="utf8"),
              ensure_ascii=False, indent=1)
    print(f"\nreference {ref_name}, {N} words, {len(out)} regions, {shown} shown. Passes that differ: "
          + ", ".join(f"{k} {v}" for k, v in cnt.most_common()))


if __name__ == "__main__":
    main()
