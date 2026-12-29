import contextlib
import io
import json
import math
import os
import shutil
from pathlib import Path

from transcript_lab.cli import main

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"
GOLDEN = ROOT / "tests" / "golden"


def timeline():
    return json.loads((DEMO / "key" / "timeline.json").read_text(encoding="utf8"))


def around(start, end):
    return f"{math.floor(start) - 2}-{math.ceil(end) + 2}"


def cases():
    data = timeline()
    platform = ["--platform", "platform-transcript.docx"]
    overlap = next(line for line in data["lines"] if line.get("overlap"))
    spans = [around(*data["planted_gate"][0]), around(overlap["start"], overlap["end"])]
    return {
        "text_platform": ["text", "platform-transcript.docx"],
        "text_final": ["text", "final.docx"],
        "compare": ["compare", "work", *platform],
        "compare_all": ["compare", "work", *platform, "--all"],
        "words": ["words", "work", *spans, "--times", "--speakers"],
        "verify": ["verify", "work", "final.txt"],
        "docx": ["docx", "work", "final.txt", "out.docx", "--title", data["title"]],
    }


def prepare(folder):
    shutil.copytree(DEMO / "job" / "work", folder / "work", ignore=shutil.ignore_patterns("audio16k.wav", "._*"))
    for source in (DEMO / "job" / "final.txt", DEMO / "job" / "final.docx", DEMO / "call" / "platform-transcript.docx"):
        shutil.copy(source, folder / source.name)
    return folder


def run(folder, argv):
    out, before = io.StringIO(), os.getcwd()
    os.chdir(folder)
    try:
        with contextlib.redirect_stdout(out):
            main(argv)
    finally:
        os.chdir(before)
    return out.getvalue()
