import argparse
import importlib.metadata
import os
import shlex
import shutil
import sys

from . import finder
from .models import MODELS, VERSIONS

OURS = {*MODELS.values(), *VERSIONS}
NOT_BY_UV = """The tool itself stays, because it was not installed with uv tool. If you ran it with uvx,
this throws away what uv keeps of it: uv cache clean"""
LAST_STEPS = """uv tool uninstall {tool} || exit
export UV_LOCK_TIMEOUT=10
uv cache clean {libraries} && uv cache prune || echo "
Its libraries are still in uv's store. This removes them later: uv cache clean"
echo "
Transcript Lab is off this computer.
To use it again: https://github.com/ML-KYBER/transcript-lab#use-it-on-your-own-recording"
"""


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


def size(folder):
    return sum(os.lstat(os.path.join(place, name)).st_size for place, _, names in os.walk(folder) for name in names)


def agreed():
    try:
        return input("Remove it? [y/N] ").strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Take Transcript Lab off this computer again: the speech models, the tool with its "
                                 "libraries, and Transcribe in the menu of Finder. It shows what goes and asks first. Your recordings, "
                                 "transcripts and work folders stay, and so do uv and ffmpeg.")
    ap.parse_args(argv)
    models, menu = downloaded(), os.path.exists(finder.HOME) and finder.ours()
    tool = os.path.exists(os.path.join(sys.prefix, "uv-receipt.toml"))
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
    print("\nYour recordings, transcripts and work folders stay, and so do uv and ffmpeg.")
    if much:
        print("Another program that uses one of these models has to download it again.")
    print()
    if not agreed():
        print("Nothing was removed")
        return
    if models:
        remove(models)
    if menu:
        finder.main(["--remove"])
    if not tool:
        print(NOT_BY_UV)
        return
    libraries = shlex.join(sorted({library.metadata["Name"] for library in importlib.metadata.distributions()}))
    sys.stdout.flush()
    os.execvp("sh", ["sh", "-c", LAST_STEPS.format(tool=shlex.quote(os.path.basename(sys.prefix)), libraries=libraries)])


if __name__ == "__main__":
    main()
