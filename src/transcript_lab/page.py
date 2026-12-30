import argparse
import base64
import html
import json
import os
import re
import tempfile

from .passes import HERE, ffmpeg, final_of
from .timing import timed

SHELL = os.path.join(HERE, "assets", "page.html")


def title_of(work):
    return os.path.basename(os.path.abspath(work)).removesuffix("-transcript")


def sound_of(work):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "sound.m4a")
        ffmpeg("-i", os.path.join(work, "audio16k.wav"), "-c:a", "aac", "-b:a", "32k", "-movflags", "+faststart", path)
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")


def build(work, final, out, title=None):
    turns, words = timed(work, final)
    told = [{"sp": t["sp"], "paras": [[] for _ in t["paras"]]} for t in turns]
    for w in words:
        told[w["turn"]]["paras"][w["para"]].append([w["w"], w["s"]])
    with open(SHELL, encoding="utf8") as f:
        shell = f.read()
    fill = {"title": html.escape(title or title_of(work)), "sound": sound_of(work),
            "turns": json.dumps(told, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")}
    with open(out, "w", encoding="utf8") as f:
        f.write(re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m[1]], shell))
    return len(words)


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Make one web page with the final transcript and its sound, to read along: a "
                                 "click on a word plays it, and a quote is copied with its name and time. It needs no internet.")
    ap.add_argument("work")
    ap.add_argument("final", nargs="?", help="default WORK/final.txt")
    ap.add_argument("out", nargs="?", help="default the name of the final text, as .html")
    ap.add_argument("--title", default=None, help="the heading, default the name of the recording")
    a = ap.parse_args(argv)
    final = final_of(a.work, a.final)
    out = a.out or os.path.splitext(final)[0] + ".html"
    count = build(a.work, final, out, a.title)
    print(f"{count} words and the sound, {os.path.getsize(out) / 1e6:.0f} MB -> {out}")


if __name__ == "__main__":
    main()
