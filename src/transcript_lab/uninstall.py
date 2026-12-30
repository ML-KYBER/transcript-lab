import argparse
import os
import shlex
import shutil
import sys

from . import finder
from .models import MODELS, VERSIONS

README = "https://github.com/ML-KYBER/transcript-lab#use-it-on-your-own-recording"
OURS = {*MODELS.values(), *VERSIONS}
NOT_BY_UV = """The tool itself stays, because it was not installed with uv tool. If you ran it with uvx,
this throws away what uv keeps of it: uv cache clean"""


def downloaded():
    try:
        from huggingface_hub import scan_cache_dir
        from huggingface_hub.errors import CacheNotFound
    except ImportError:
        return None
    try:
        cache = scan_cache_dir()
    except CacheNotFound:
        return None
    return cache.delete_revisions(*(version.commit_hash for repo in cache.repos if repo.repo_id in OURS for version in repo.revisions))


def remove(models):
    models.execute()
    for name in OURS:
        for place in ("", ".locks"):
            shutil.rmtree(os.path.join(models.cache_dir, place, "models--" + name.replace("/", "--")), ignore_errors=True)


def installed(folder):
    return os.path.exists(os.path.join(folder, "uv-receipt.toml"))


def size(folder):
    return sum(os.lstat(os.path.join(place, name)).st_size for place, _, names in os.walk(folder) for name in names)


def from_homebrew():
    tools = os.path.dirname(sys.prefix)
    others = [name for name in os.listdir(tools) if name != os.path.basename(sys.prefix) and installed(os.path.join(tools, name))]
    return [name for name in ("uv", "ffmpeg") if "/Cellar/" in os.path.realpath(shutil.which(name) or "") and not (name == "uv" and others)]


def yes(question):
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Take Transcript Lab off this computer again: the speech models, the tool with its "
                                 "libraries, and Transcribe in the menu of Finder. It shows what goes and asks first. Your recordings "
                                 "and transcripts stay.")
    ap.parse_args(argv)
    models, menu, tool = downloaded(), os.path.exists(finder.HOME) and finder.ours(), installed(sys.prefix)
    much = models.expected_freed_size if models else 0
    goes = [(much, "the speech models")] if much else []
    goes += [(size(sys.prefix), "the tool and its libraries")] if tool else []
    goes += [(0, "Transcribe in the right-click menu of Finder")] if menu else []
    if not goes:
        print(f"There is nothing to remove.\n{NOT_BY_UV}")
        return
    print("This goes:\n")
    for space, what in goes:
        print(f"  {f'{space / 1e9:.1f} GB' if space else '':>7s}  {what}")
    others = " Another program that uses one of these models has to download it again." if much else ""
    print(f"\nYour recordings and transcripts stay.{others}\n")
    if not yes("Remove it?"):
        print("Nothing was removed")
        return
    more = from_homebrew() if tool else []
    if more and not yes(f"It also needed {' and '.join(more)}. Remove that too? Say no if you use it for anything else."):
        more = []
    if models:
        remove(models)
    if menu:
        finder.main(["--remove"])
    if not tool:
        print(NOT_BY_UV)
        return
    steps = [["uv", "tool", "uninstall", os.path.basename(sys.prefix)]]
    if "uv" in more:
        steps += [["uv", "cache", "clean"], ["uv", "python", "uninstall", "--all"]]
    steps += [["brew", "uninstall", name] for name in more]
    left = "" if "uv" in more else "\nuv keeps the libraries it downloaded, for the next time. To free that space as well: uv cache clean"
    steps += [["echo", f"\nTranscript Lab is off this computer.{left}\nTo use it again: {README}"]]
    first, *rest = map(shlex.join, steps)
    sys.stdout.flush()
    os.execvp("sh", ["sh", "-c", f"{first} && {{ {'; '.join(rest)}; }}"])


if __name__ == "__main__":
    main()
