import importlib
import json
import sys
import zipfile

from . import __version__

JOB = {
    "asr": "transcribe a recording, find the speakers, write a draft and a worksheet",
    "edit": "finish the text on a page in your browser",
    "docx": "make the Word file",
    "srt": "make subtitles",
    "page": "make a web page with the text and the sound",
    "finder": "put Transcribe in the right-click menu of Finder",
    "uninstall": "take it all off this computer again, the speech models included",
}
CLOSER = {
    "demo": "try the page on a demo call, no models needed",
    "compare": "list the places where the passes disagree, or check a platform's transcript",
    "speakers": "say who speaks, by itself or from stretches you mark",
    "words": "show what each pass heard in a time window",
    "acoustics": "print energy, pitch and the leading voice per 20 ms",
    "score": "measure how well each wording fits a short clip",
    "verify": "check the final text against the passes",
    "text": "print the text of a platform transcript (.docx)",
}
COMMANDS = {**JOB, **CLOSER}


def usage():
    lines = ["usage: tlab COMMAND [options]"]
    for title, commands in (("a job, from start to end:", JOB), ("to look closer:", CLOSER)):
        lines += ["", title, *(f"  {name:10s} {text}" for name, text in commands.items())]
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
