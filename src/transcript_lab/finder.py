import argparse
import html
import os
import shlex
import shutil
import subprocess
import sys

from .passes import HERE

HOME = os.path.expanduser("~/Library/Services/Transcribe.workflow/Contents")
PARTS = ["document.wflow", "Info.plist"]
LANGUAGES = {"English": "en", "Danish": "da", "German": "de", "French": "fr", "Spanish": "es", "Italian": "it", "Dutch": "nl",
             "Polish": "pl", "Portuguese": "pt", "Greek": "el", "Swedish": "sv", "Norwegian": "no", "Finnish": "fi"}
ASK = """on run names
    activate
    set picked to choose from list names with title "Transcript Lab" with prompt "Which language is spoken?" default items {item 1 of names}
    if picked is false then return ""
    return item 1 of picked
end run"""
TELL = """on run told
    display notification (item 1 of told) with title "Transcript Lab"
end run"""
WARN = """on run told
    activate
    display alert "Transcript Lab" message (item 1 of told)
end run"""


def script(text, *words):
    return subprocess.run(["osascript", "-e", text, *words], capture_output=True, text=True).stdout.strip()


def command(name, *words):
    return [sys.executable, "-m", "transcript_lab", name, *words]


def install():
    run = f"export PATH={shlex.quote(os.environ['PATH'])}\n{shlex.join(command('finder'))} \"$@\""
    os.makedirs(HOME, exist_ok=True)
    for name in PARTS:
        with open(os.path.join(HERE, "assets", "finder", name), encoding="utf8") as f:
            text = f.read().replace("{{RUN}}", html.escape(run, quote=False))
        with open(os.path.join(HOME, name), "w", encoding="utf8") as f:
            f.write(text)


def ours():
    path = os.path.join(HOME, PARTS[0])
    if not os.path.exists(path):
        return not os.path.exists(os.path.dirname(HOME))
    with open(path, "rb") as f:
        return b"transcript_lab" in f.read()


def transcribe(files):
    name, pages = script(ASK, *LANGUAGES), []
    if name not in LANGUAGES:
        return
    for path in files:
        script(TELL, f"Working on {os.path.basename(path)}. A page opens when it is done.")
        done = subprocess.run(command("asr", path, "--lang", LANGUAGES[name]), capture_output=True, text=True)
        if done.returncode:
            script(WARN, (done.stderr.strip() or "It stopped without a message.").splitlines()[-1])
        else:
            pages.append(subprocess.Popen(command("edit", os.path.splitext(path)[0] + "-transcript"), stdout=subprocess.DEVNULL))
    for page in pages:
        page.wait()


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Put Transcribe in the menu you get when you right-click a recording in Finder, "
                                 "under Quick Actions or Services. It asks for the language, transcribes, and opens the page of tlab edit.")
    ap.add_argument("files", nargs="*", help="recordings to transcribe that way now; the menu uses this itself")
    ap.add_argument("--remove", action="store_true", help="take Transcribe out of the menu again")
    a = ap.parse_args(argv)
    if sys.platform != "darwin":
        sys.exit("Finder is only on a Mac")
    if a.files:
        transcribe(a.files)
        return
    if not ours():
        sys.exit(f"{os.path.dirname(HOME)} is there already and not from this tool")
    if a.remove:
        shutil.rmtree(os.path.dirname(HOME), ignore_errors=True)
    else:
        install()
    subprocess.run(["/System/Library/CoreServices/pbs", "-flush"], capture_output=True)
    print("Transcribe is out of the menu" if a.remove else
          "Right-click a recording in Finder and choose Transcribe, under Quick Actions or Services.\n"
          "To take it out again: tlab finder --remove")


if __name__ == "__main__":
    main()
