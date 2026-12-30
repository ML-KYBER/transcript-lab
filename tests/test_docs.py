import argparse
import json
import os
import re
import shlex
from html import unescape

import pytest

from conftest import ROOT, load_hygiene
from transcript_lab.cli import COMMANDS, main
from transcript_lab.passes import ORDER

hygiene = load_hygiene()
PAGES = [n for n in hygiene.tracked(ROOT) if n.endswith((".md", ".html"))]
TEXTS = ["platform", "co2", "pk3", "wv3", "qw3", "final"]
HEADINGS = ["Platform", "Cohere Transcribe 2.0", "Parakeet v3", "Whisper large-v3", "Qwen3-ASR 1.7B", "Finished"]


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


def table(header, page="docs/demo.md"):
    lines = read(page).split("\n")
    cells = [[c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else None for line in lines]
    assert header in cells, f"{page} has no table headed {header}"
    rows = []
    for row in cells[cells.index(header) + 2:]:
        if row is None:
            break
        rows.append(row)
    return rows


def results():
    return json.loads(read("demo/results.json"))


@pytest.mark.parametrize("page", ["README.md", "docs/demo.md"])
def test_word_error_table_equals_the_results(page):
    rows = table(["Text", "Word errors", "Rate"], page)
    clean = results()["clean"]
    assert [r[1:] for r in rows] == [[str(clean[n]["errors"]), f"{clean[n]['wer'] * 100:.1f}%"] for n in TEXTS]


def test_trap_table_equals_the_results():
    rows = table(["Check", *HEADINGS])
    shown = {True: "yes", False: "no", None: "n/a"}
    want = [[v if isinstance(v, str) else shown[v] for v in (trap["results"][n] for n in TEXTS)] for trap in results()["traps"]]
    assert [r[1:] for r in rows] == want


def test_the_demo_page_tells_the_stored_job():
    found, listed = results(), read("tests/golden/compare.txt").split("\n")
    places, shown = re.search(r"(\d+) regions, (\d+) shown", "\n".join(listed)).groups()
    lines = [line for line in code("docs/demo.md") if re.match(r"\d\d:\d\d\.\d \[", line)]
    assert lines and set(lines) <= set(listed)
    scores = json.loads(read("demo/job/work/scores_jobs.json"))["order-booking"]["scores"]
    for wording, *told in table(["Up to the second voice", "Whisper large-v3", "Qwen3-ASR 1.7B"]):
        end = wording.strip('"').removeprefix("...")
        assert told == [f"{next(p for p, text in scores[n] if text.endswith(end)):.2f}" for n in ("wv3", "qw3")]
    first, voices, style = found["agreement"], found["speakers"]["voice_models"], found["final_style"]
    beyond = voices["outside_the_seeds"]
    said = {
        "docs/demo.md": [
            f"{found['asr']['total']:.0f} seconds of model time",
            f"**Where the passes disagree.** {places} places. `tlab compare` prints {shown} of them",
            f"where it is now {shown} of {places}.",
            f"{found['speakers']['platform']['share']:.1%} in the platform's transcript, {voices['share']:.1%} in the first run",
            f"learnt the voices from {voices['seed_seconds']:.0f} of the call's {int(found['asr']['audio_seconds'])} seconds. "
            f"Of the {beyond['words']} words outside those stretches, {beyond['share']:.1%} are right.",
            "they make {}, {}, {} and {}.".format(*(v["errors"] for v in found["verbatim"].values())),
            f"{style['words_written_differently']} words in punctuation or capitals, and {style['paragraphs']['final']} paragraphs "
            f"where the key has {style['paragraphs']['key']}.",
        ],
        "docs/limits.md": [
            f"{found['asr']['audio_seconds'] / 60:.1f} minutes took {found['asr']['total']:.0f} seconds of model time",
        ],
        "README.md": [
            f"the first pass is wrong in {first['wrong_places']} places. "
            f"In {first['where_another_pass_differs']} of them another pass differs",
        ],
    }
    assert not [(page, text) for page, texts in said.items() for text in texts if text not in read(page)]


def bench():
    return json.loads(read("bench/results.json"))


def test_model_table_equals_the_benchmark():
    rows = table(["Model", "Word errors", "Rate", "Start of a word, middle error"], "docs/choosing-the-models.md")
    found = bench()
    want = [[str(m["errors"]), f"{m['errors'] / found['words']:.1%}", "borrowed" if n == "qw3" else f"{found['times'][n]['median']:.2f} s"]
            for n, m in sorted(found["models"].items(), key=lambda x: x[1]["errors"])]
    assert [r[1:] for r in rows] == want


def test_set_table_equals_the_benchmark():
    rows = table(["Set", "Errors in the draft", "Not in the list", "Shared by all four", "Places a minute"], "docs/choosing-the-models.md")
    want = [[s["label"], *(str(s[k]) for k in ("draft", "unlisted", "shared", "listed_a_minute"))]
            for s in bench()["sets"].values() if s["label"]]
    assert [[r[0].split(":")[0].lower(), *r[1:]] for r in rows] == [[w[0].lower(), *w[1:]] for w in want]


def test_dispute_table_equals_the_benchmark():
    rows = table(["Choose the wording", "Places", "Right"], "docs/choosing-the-models.md")
    found = bench()["disputes"]
    want = [found["one_score"][n]["all"] for n in ("wv3", "wtu", "qw3")] + [found[k] for k in (
        "both_whispers_agree", "both_scores_agree", "both_scores_agree_by_3", "three_passes_against_one",
        "most_passes_and_both_scores", "most_passes_and_both_scores_by_3")]
    assert [r[1:] for r in rows] == [[str(w["places"]), f"{w['right'] / w['places']:.0%}"] for w in want]


def test_numbers_in_the_text_equal_the_benchmark():
    found = bench()
    calls = {s["label"]: s["calls_where_ours_is"] for s in found["sets"].values() if s["label"]}
    old, ultra, turbo = (calls[n] for n in ("version 1.1", "Parakeet Ultra for v3", "Whisper turbo for large-v3"))
    names, disputes = found["names"], found["disputes"]
    against = disputes["both_scores_against_three_passes"]
    rate = {k: f"{v['right'] / v['places']:.0%}" for k, v in disputes.items() if "places" in v}
    said = {
        "docs/choosing-the-models.md": [
            f"{found['calls']} stretches of about three minutes",
            f"{found['minutes']} minutes and {found['words']:,} words",
            f"the draft is better in {old['draft']['better']} calls and worse in {old['draft']['worse']}.",
            f"fewer errors stay out of the list in {old['unlisted']['better']} calls, more in {old['unlisted']['worse']}.",
            f"fewer errors are shared by all four in {old['shared']['better']} calls, more in {old['shared']['worse']}.",
            f"more errors are shared in {ultra['shared']['better']} calls and fewer in {ultra['shared']['worse']}.",
            f"in {turbo['shared']['better']} calls against {turbo['shared']['worse']}.",
            f"there are {disputes['one_score']['qw3']['all']['places']} places",
            f"they were wrong in {against['places'] - against['right']} of {against['places']} places.",
            f"Qwen was right in {rate['scores_differ_qwen']} of those places, Whisper in {rate['scores_differ_whisper']}.",
            f"it wrote {names['right']['qw3-named']} of the {names['places']} names right, against {names['right']['qw3']} without.",
            f"{names['errors_in_all_words_with_the_names_given']} errors in all, against {found['models']['qw3']['errors']}.",
        ],
        "docs/limits.md": [
            f"the {found['minutes']} minutes of the benchmark took {sum(found['models'][n]['seconds'] for n in ORDER)} seconds",
        ],
        "docs/steps.md": [
            f"right in {rate['most_passes_and_both_scores']} of such places, "
            f"and in {rate['most_passes_and_both_scores_by_3']} where each score led by 3 or more.",
        ],
    }
    assert not [(page, text) for page, texts in said.items() for text in texts if text not in read(page)]
