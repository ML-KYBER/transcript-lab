import argparse
import sys

from .passes import align, final_of, load_all, norm, read_final, spoken, ts


def stretches(test, size):
    i = 0
    while i < size:
        j = i
        while j < size and test(j):
            j += 1
        if j > i:
            yield i, j
        i = j + 1


def lists(work, final, pair=None):
    P = load_all(work)
    fin = [{"n": n} for t in read_final(final) for p in t["paras"] for n in norm(p)]
    pair = pair or list(P)[:2]
    if any(n not in P for n in pair):
        sys.exit(f"there is no pass {' or '.join(n for n in pair if n not in P)}, only {', '.join(P)}")
    heard_by, starts, dropped = [set() for _ in fin], {}, {n: [] for n in pair}
    for name, h in P.items():
        for _, i1, i2, j1, j2 in align(fin, h):
            heard = text(h, j1, j2)
            if spoken(text(fin, i1, i2)) == spoken(heard):
                for i in range(i1, i2):
                    heard_by[i].add(name)
                    starts.setdefault(i, h[min(j1 + i - i1, j2 - 1)]["s"])
            elif name in pair and heard:
                dropped[name].append((i1, heard.split(), h[j1]["s"]))

    def place(i, j, words, t=None):
        when = t if t is not None else next((starts[k] for k in range(i, -1, -1) if k in starts), 0.0)
        return {"t": when, "pre": text(fin, max(0, i - 4), i), "words": words, "post": text(fin, j, j + 3)}

    left_out = []
    if len(pair) > 1:
        other = {i: words for i, words, _ in dropped[pair[1]]}
        for i, words, t in dropped[pair[0]]:
            near = next((k for k in (i - 1, i, i + 1) if k in other), None)
            both = [w for w in words if w in other.get(near, [])]
            if both:
                left_out.append(place(i, i, " ".join(both), t))
    return {"words": len(fin), "pair": pair, "left_out": left_out,
            "unheard": [place(i, j, text(fin, i, j)) for i, j in stretches(lambda k: not heard_by[k], len(fin))],
            "alone": [dict(place(i, j, text(fin, i, j)), by=min(heard_by[i]))
                      for i, j in stretches(lambda k: len(heard_by[k]) == 1 < len(P), len(fin))]}


def text(tokens, a, b):
    return " ".join(t["n"] for t in tokens[a:b])


def shown(p, words):
    return f"...{p['pre']} [{words}] {p['post']}..."


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Check a final transcript against the passes: words no pass "
                                 "heard, words two passes heard that were left out, and words only one pass backs.")
    ap.add_argument("work")
    ap.add_argument("final", nargs="?", help="default WORK/final.txt")
    ap.add_argument("--pair", default=None, help="the two passes for the second list, default the first two")
    a = ap.parse_args(argv)
    found = lists(a.work, final_of(a.work, a.final), a.pair and a.pair.split(","))
    print("== in the final text but heard by no pass (each must be a deliberate fix: names, notation):")
    for p in found["unheard"]:
        print(ts(p["t"]), shown(p, p["words"]))
    if len(found["pair"]) > 1:
        print(f"\n== heard by both {' and '.join(found['pair'])} but left out (each must be a filler, restart or self-correction):")
        for p in found["left_out"]:
            print(ts(p["t"]), shown(p, "-" + p["words"]))
        print("\n== backed by one pass only (check the close calls):")
        for p in found["alone"]:
            print(ts(p["t"]), f"only {p['by']}:", shown(p, p["words"]))
    print(f"\n{found['words']} words, {sum(len(p['words'].split()) for p in found['unheard'])} heard by no pass.")


if __name__ == "__main__":
    main()
