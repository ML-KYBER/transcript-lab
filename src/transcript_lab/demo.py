import argparse
import os
import shutil
import tempfile

from . import acoustics, compare, verify, words
from .passes import HERE

README = "https://github.com/ML-KYBER/transcript-lab#use-it-on-your-own-recording"
FILES = {"work": ("job", "work"), "final.txt": ("job", "final.txt"), "platform.docx": ("call", "platform-transcript.docx")}
STEPS = [
    ("tlab compare: where the passes heard different words", compare, ["work", "--platform", "platform.docx"]),
    ('tlab words: every pass hears "changed" here', words, ["work", "02:47-02:52"]),
    ("tlab acoustics: but the start of that word is cut off", acoustics, ["work", "02:50.2-02:50.4"]),
    ("tlab verify: the finished text against the passes", verify, ["work", "final.txt"]),
]


def source():
    packed = os.path.join(HERE, "assets", "demo")
    return packed if os.path.isdir(packed) else os.path.join(HERE, "..", "..", "demo")


def main(argv=None, prog=None):
    argparse.ArgumentParser(prog=prog, description="Walk through a finished job: six minutes of an invented company's "
                            "earnings call. Needs no models and leaves no files.").parse_args(argv)
    print("Six minutes of an invented earnings call, already transcribed four times.")
    print("co2 is Cohere Transcribe, pk3 Parakeet, wv3 Whisper, qw3 Qwen, and pl the webcast platform.")
    with tempfile.TemporaryDirectory() as folder:
        paths = {name: os.path.join(folder, name) for name in FILES}
        for name, place in FILES.items():
            copy = shutil.copytree if name == "work" else shutil.copyfile
            copy(os.path.join(source(), *place), paths[name])
        for title, command, args in STEPS:
            print(f"\n\n{title}\n{'-' * len(title)}\n")
            command.main([paths.get(arg, arg) for arg in args])
    print(f"\n\nThat was a finished job. For your own recording:\n{README}")


if __name__ == "__main__":
    main()
