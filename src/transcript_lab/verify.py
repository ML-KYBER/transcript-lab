import argparse
import difflib
import sys

from .passes import load_all, norm, read_final, ts


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Check a final transcript against the passes: words no pass "
                                 "heard, words both model families heard that were left out, and words only one "
                                 "pass backs.")
    ap.add_argument("work")
    ap.add_argument("final")
    ap.add_argument("--pair", default=None, help="two passes from different families, default the first parakeet and whisper")
    a = ap.parse_args(argv)
    P = load_all(a.work)
    fin = [n for t in read_final(a.final) for p in t["paras"] for n in norm(p)]
    pair = a.pair.split(",") if a.pair else [next((n for n in P if n.startswith(x)), None) for x in ("pk", "w")]
    if len(pair) != 2 or any(n not in P for n in pair):
        sys.exit(f"verify needs one Parakeet and one Whisper pass, and there is only {', '.join(P)}")
    sup = [set() for _ in fin]
    tmap, dels = {}, {n: [] for n in pair}
    for name, h in P.items():
        sm = difflib.SequenceMatcher(a=fin, b=[w["n"] for w in h], autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for d in range(i2 - i1):
                    sup[i1 + d].add(name)
                    tmap.setdefault(i1 + d, h[j1 + d]["s"])
            elif name in dels and j2 > j1:
                dels[name].append((i1, [w["n"] for w in h[j1:j2]], h[j1]["s"]))

    def when(i):
        for k in range(i, -1, -1):
            if k in tmap:
                return ts(tmap[k])
        return "00:00.0"

    def ctx(i, j):
        return f"...{' '.join(fin[max(0, i - 4):i])} [{' '.join(fin[i:j])}] {' '.join(fin[j:j + 3])}..."

    def runs(test):
        i = 0
        while i < len(fin):
            if test(i):
                j = i
                while j < len(fin) and test(j):
                    j += 1
                yield i, j
                i = j
            else:
                i += 1

    print("== in the final text but heard by no pass (each must be a deliberate fix: names, notation):")
    for i, j in runs(lambda k: not sup[k]):
        print(f"{when(i)} {ctx(i, j)}")
    print(f"\n== heard by both {pair[0]} and {pair[1]} but left out (each must be a filler, restart or self-correction):")
    other = {i: (ws, t) for i, ws, t in dels[pair[1]]}
    for i, ws, t in dels[pair[0]]:
        for k in (i - 1, i, i + 1):
            if k in other:
                common = [w for w in ws if w in other[k][0]]
                if common:
                    print(f"{ts(t)} ...{' '.join(fin[max(0, i - 4):i])} [-{' '.join(common)}] {' '.join(fin[i:i + 3])}...")
                break
    print("\n== backed by one pass only (check the close calls):")
    for i, j in runs(lambda k: len(sup[k]) == 1):
        print(f"{when(i)} only {next(iter(sup[i]))}: {ctx(i, j)}")
    print(f"\n{len(fin)} words, {sum(1 for s in sup if not s)} heard by no pass.")


if __name__ == "__main__":
    main()
