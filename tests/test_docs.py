import argparse
import json
import os
import re
import shlex
from html import unescape

import pytest

from conftest import ROOT, load_hygiene
from transcript_lab.cli import COMMANDS, main

hygiene = load_hygiene()
PAGES = [n for n in hygiene.tracked(ROOT) if n.endswith((".md", ".html"))]
TEXTS = ["platform", "pk2", "pk3", "wv3", "wtu", "final"]
HEADINGS = ["Platform", "Parakeet v2", "Parakeet v3", "Whisper large-v3", "Whisper turbo", "Finished"]


def read(name):
    return (ROOT / name).read_text(encoding="utf8")


def exists(target):
    folder = ROOT
    for part in target.split("/"):
        if part in ("", "."):
            continue
        if not folder.is_dir() or part not in os.listdir(folder):
            return False
        folder = folder / part
    return True


@pytest.mark.parametrize("page", PAGES)
def test_links_and_images_resolve(page):
    broken = []
    for line, url in hygiene.links(page, read(page)):
        target = hygiene.local_target(page, url)
        if target is not None and (url.startswith("/") or target.startswith("..") or not exists(target)):
            broken.append(f"{page}:{line}: {url}")
    assert not broken, "\n".join(broken)


def code(page):
    text = read(page)
    if page.endswith(".html"):
        for m in re.finditer(r"<(code|pre)\b[^>]*>(.*?)</\1>", text, flags=re.S):
            yield from unescape(re.sub(r"<[^>]+>", "", m.group(2))).split("\n")
        return
    fence = r"^ *```[^\n]*\n(.*?)^ *```"
    for m in re.finditer(fence, text, flags=re.S | re.M):
        yield from m.group(1).replace("\\\n", " ").split("\n")
    for m in re.finditer(r"`([^`\n]+)`", re.sub(fence, "", text, flags=re.S | re.M)):
        yield m.group(1)


def calls(page):
    for line in code(page):
        for part in re.split(r"(?<![\w./-])tlab(?=\s)", line)[1:]:
            part = re.split(r"\s(?:\||&&|>|;)\s", part)[0]
            try:
                words = shlex.split(part.replace("[", " ").replace("]", " "))
            except ValueError:
                words = part.split()
            if words and re.fullmatch(r"[a-z]+", words[0]):
                yield words[0], [w.split("=")[0] for w in words[1:] if re.match(r"--?[a-z]", w)]


def options(command, monkeypatch):
    class Caught(Exception):
        pass

    def catch(parser, *args, **kwargs):
        raise Caught(set(parser._option_string_actions))

    with monkeypatch.context() as patch:
        patch.setattr(argparse.ArgumentParser, "parse_args", catch)
        try:
            main([command])
        except Caught as caught:
            return caught.args[0]


@pytest.mark.parametrize("page", PAGES)
def test_commands_and_options_exist(page, monkeypatch):
    wrong = []
    for command, used in calls(page):
        if command not in COMMANDS:
            wrong.append(f"tlab {command}")
            continue
        known = options(command, monkeypatch)
        wrong += [f"tlab {command} {option}" for option in used if option not in known]
    assert not wrong, f"{page}: {wrong}"


def table(header):
    lines = read("docs/demo.md").split("\n")
    cells = [[c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else None for line in lines]
    assert header in cells, f"docs/demo.md has no table headed {header}"
    rows = []
    for row in cells[cells.index(header) + 2:]:
        if row is None:
            break
        rows.append(row)
    return rows


def results():
    return json.loads(read("demo/results.json"))


def test_word_error_table_equals_the_results():
    rows = table(["Text", "Word errors", "Rate"])
    clean = results()["clean"]
    assert [r[1:] for r in rows] == [[str(clean[n]["errors"]), f"{clean[n]['wer'] * 100:.1f}%"] for n in TEXTS]


def test_trap_table_equals_the_results():
    rows = table(["Check", *HEADINGS])
    shown = {True: "yes", False: "no", None: "n/a"}
    want = [[v if isinstance(v, str) else shown[v] for v in (trap["results"][n] for n in TEXTS)] for trap in results()["traps"]]
    assert [r[1:] for r in rows] == want
