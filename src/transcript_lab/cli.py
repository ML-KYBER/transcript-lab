import importlib
import json
import sys
import zipfile

from . import __version__

COMMANDS = {
    "demo": "walk through a finished job, no models needed",
    "asr": "transcribe a recording four times with two model families",
    "text": "print the text of a platform transcript (.docx)",
    "speakers": "train a voice model per speaker and label every word",
    "compare": "list the regions where the passes disagree",
    "score": "score candidate wordings for a disputed clip against the audio",
    "words": "show what each pass heard in a time window",
    "acoustics": "print energy, pitch and the leading voice per 20 ms",
    "verify": "check a final transcript against the passes",
    "docx": "build the Word file from a final transcript",
}


def usage():
    lines = ["usage: tlab COMMAND [options]", "", "commands, in the order of a job:"]
    lines += [f"  {name:10s} {text}" for name, text in COMMANDS.items()]
    lines += ["", "tlab COMMAND --help shows the options of one command."]
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(usage())
        return 0
    if argv[0] in ("-V", "--version"):
        print(f"tlab {__version__}")
        return 0
    name = argv[0]
    if name not in COMMANDS:
        print(f"tlab: unknown command '{name}'\n\n{usage()}", file=sys.stderr)
        return 2
    module = importlib.import_module(f"{__package__}.{name}")
    try:
        return module.main(argv[1:], prog=f"tlab {name}")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, zipfile.BadZipFile) as error:
        sys.exit(f"tlab {name}: {error}")


if __name__ == "__main__":
    sys.exit(main())
