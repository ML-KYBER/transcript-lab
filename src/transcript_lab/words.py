import argparse
import json
import os

from .passes import names, ts, window


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Show what each pass heard in a time window.")
    ap.add_argument("work")
    ap.add_argument("spans", nargs="+", help="mm:ss-mm:ss")
    ap.add_argument("--passes", default=None, help="comma-separated passes, default all")
    ap.add_argument("--times", action="store_true", help="start time and confidence per word")
    ap.add_argument("--speakers", action="store_true", help="the voice of each word and its lead over the next one, and the pitch if you "
                    "ran tlab speakers with --speaker")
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
                print(f"{n:4s} " + "  ".join(f"{ts(w['s'], 2)} {w['w']}({w['p']:.2f})" for w in ws))
            else:
                print(f"{n:4s} " + " ".join(w["w"] for w in ws))
        if spk:
            for w in spk["words"]:
                if lo <= w["s"] <= hi:
                    pitch = f" pitch {w['f0']:4.0f}" if w["f0"] else ""
                    voice = f"voice {w['raw_sp'][:14]:14s} margin {w['margin']:5.1f}{pitch}"
                    print(f"     {ts(w['s'], 2)} {w['sp'][:14]:14s} {voice} | {w['w']}")


if __name__ == "__main__":
    main()
