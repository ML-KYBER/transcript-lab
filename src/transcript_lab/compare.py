import argparse
import json
import os
import sys
from collections import Counter

from .passes import names, platform_words, spoken, ts, window
from .places import find_places
from .platform_check import report


def short(s, n=150):
    return s if len(s) <= n else s[:n] + "..."


def line(p, passes):
    alts = {}
    for n in passes:
        if p[n] is not None:
            alts.setdefault(p[n], []).append(n)
    alt = " | ".join(f"{'/'.join(v)}: {short(k) or '(nothing)'}" for k, v in alts.items() if spoken(k) != spoken(p["ref"]))
    return (f"{ts(p['t'])} {p['kind']} [{'+'.join(p['differ'])}] ...{p['pre']} [{short(p['ref']) or '(nothing)'}] {p['post']}...  -> {alt}")


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="List every region where the passes disagree, with the "
                                 "passes that differ. A pass that differs alone is only listed if it is Parakeet or Qwen, or if it "
                                 "wrote a name you gave to tlab asr. Writes WORK/regions.json. With --platform it also checks the "
                                 "platform's transcript and writes WORK/platform-check.txt.")
    ap.add_argument("work")
    ap.add_argument("--ref", default=None, help="the pass the others are aligned to, default the first")
    ap.add_argument("--platform", default=None, help="the platform's .docx, shown as an extra opinion (pl)")
    ap.add_argument("--all", action="store_true", help="also show regions where only one pass, or only the platform, differs")
    ap.add_argument("--span", default=None, help="mm:ss-mm:ss")
    a = ap.parse_args(argv)
    there = names(a.work)
    if a.ref and a.ref not in there:
        sys.exit(f"there is no pass {a.ref}, only {', '.join(there)}")
    ref_name, ref, places = find_places(a.work, a.ref, platform_words(a.platform) if a.platform else None, a.all)
    passes = [n for n in there if n != ref_name] + (["pl"] if a.platform else [])
    lo, hi = window(a.span) if a.span else (0, 1e9)
    shown = [p for p in places if lo <= p["t"] < hi and (p["listed"] or a.all)]
    for p in shown:
        print(line(p, passes))
    with open(os.path.join(a.work, "regions.json"), "w", encoding="utf8") as f:
        json.dump({"ref": ref_name, "regions": places}, f, ensure_ascii=False, indent=1)
    counts = Counter("+".join(p["differ"]) for p in places)
    print(f"\nreference {ref_name}, {len(ref)} words, {len(places)} regions, {len(shown)} shown. Passes that differ: "
          + ", ".join(f"{k} {v}" for k, v in counts.most_common()))
    if a.platform and not a.span:
        text, path = "\n".join(report(a.work, a.platform)), os.path.join(a.work, "platform-check.txt")
        with open(path, "w", encoding="utf8") as f:
            f.write(text + "\n")
        print(f"\n{text}\n\n-> {path}")


if __name__ == "__main__":
    main()
