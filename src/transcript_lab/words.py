import argparse
import json
import os

from .passes import names, window


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Show what each pass heard in a time window.")
    ap.add_argument("work")
    ap.add_argument("spans", nargs="+", help="mm:ss-mm:ss")
    ap.add_argument("--passes", default=None, help="comma-separated passes, default all")
    ap.add_argument("--times", action="store_true", help="start time and confidence per word")
    ap.add_argument("--speakers", action="store_true", help="per-word voice label, margin and pitch from the speakers step")
    a = ap.parse_args(argv)
    use = a.passes.split(",") if a.passes else names(a.work)
    data = {n: json.load(open(os.path.join(a.work, f"pass_{n}.json"), encoding="utf8"))["words"] for n in use}
    spk = None
    if a.speakers:
        spk = json.load(open(os.path.join(a.work, "speakers.json"), encoding="utf8"))
    for span in a.spans:
        lo, hi = window(span)
        print(f"=== {span}")
        for n in use:
            ws = [w for w in data[n] if lo <= w["s"] <= hi]
            if a.times:
                print(f"{n:4s} " + " ".join(f"{w['s']:.2f}:{w['w']}({w['p']:.2f})" for w in ws))
            else:
                print(f"{n:4s} " + " ".join(w["w"] for w in ws))
        if spk:
            for w in spk["words"]:
                if lo <= w["s"] <= hi:
                    print(f"     {w['s']:8.2f} {w['sp'][:14]:14s} voice {w['raw_sp'][:14]:14s} margin {w['margin']:5.1f}"
                          f" pitch {w['f0'] or 0:4.0f} | {w['w']}")


if __name__ == "__main__":
    main()
