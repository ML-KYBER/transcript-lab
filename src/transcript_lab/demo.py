import argparse
import os
import shutil
import tempfile

from . import acoustics, compare, edit, verify, words
from .passes import HERE

README = "https://github.com/ML-KYBER/transcript-lab#use-it-on-your-own-recording"
FILES = {"work": ("job", "work"), "final.txt": ("job", "final.txt"), "platform.docx": ("call", "platform-transcript.docx")}
NAME = "Lumavik Q3 2026"
PAGE = """Six minutes of an invented earnings call. Settle a few places, give the speakers their names
and make a file. Nothing is kept. To stop, close the page and press Ctrl-C here."""
STEPS = [
    ("tlab compare: where the passes heard different words", compare, ["work", "--platform", "platform.docx"]),
    ('tlab words: every pass hears "changed" here', words, ["work", "02:47-02:52"]),
    ("tlab acoustics: but the start of that word is cut off", acoustics, ["work", "02:50.2-02:50.4"]),
    ("tlab verify: the finished text against the passes", verify, ["work", "final.txt"]),
]


def source():
    packed = os.path.join(HERE, "assets", "demo")
    return packed if os.path.isdir(packed) else os.path.join(HERE, "..", "..", "demo")


def copied(folder):
    paths = {name: os.path.join(folder, name) for name in FILES}
    for name, place in FILES.items():
        copy = shutil.copytree if name == "work" else shutil.copyfile
        copy(os.path.join(source(), *place), paths[name])
    return paths


def walk(paths):
    print("Six minutes of an invented earnings call, already transcribed four times.")
    print("co2 is Cohere Transcribe, pk3 Parakeet, wv3 Whisper, qw3 Qwen, and pl the webcast platform.")
    for title, command, args in STEPS:
        print(f"\n\n{title}\n{'-' * len(title)}\n")
        command.main([paths.get(arg, arg) for arg in args])
    print(f"\n\nThat was a finished job. For your own recording:\n{README}")


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Open the demo call on the page of tlab edit: six minutes of an invented "
                                 "company's earnings call, ready to be settled. Needs no models and leaves no files.")
    ap.add_argument("--terminal", action="store_true", help="walk through the finished job here instead, without a browser")
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as folder:
        paths = copied(folder)
        if a.terminal:
            walk(paths)
        else:
            work = os.path.join(folder, NAME)
            os.rename(paths["work"], work)
            edit.show(edit.Job(work), f"{PAGE}\n\nFor your own recording: {README}")


if __name__ == "__main__":
    main()
