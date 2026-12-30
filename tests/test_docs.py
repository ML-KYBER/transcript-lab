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
            part = re.split(r"\s(?:\||&&|>)\s|;\s", part)[0]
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


def test_word_error_table_equals_the_results():
    rows, clean = table(["Text", "Word errors", "Rate"]), results()["clean"]
    assert [r[1:] for r in rows] == [[str(clean[n]["errors"]), f"{clean[n]['wer'] * 100:.1f}%"] for n in TEXTS]


def test_trap_table_equals_the_results():
    rows = table(["Check", *HEADINGS])
    shown = {True: "yes", False: "no", None: "n/a"}
    want = [[v if isinstance(v, str) else shown[v] for v in (trap["results"][n] for n in TEXTS)] for trap in results()["traps"]]
    assert [r[1:] for r in rows] == want


def test_the_demo_page_tells_the_stored_job():
    found, page, worksheet = results(), read("docs/demo.md"), read("demo/job/work/worksheet.md")
    marks = [line for line in code("docs/demo.md") if re.match(r"\[\d+ [a-z ]+, \d", line)]
    assert marks and all(m in worksheet for m in marks)
    scores = json.loads(read("demo/job/work/scores_jobs.json"))["fourth-whole"]["scores"]
    for wording, *told in table(["The whole exchange", "Whisper large-v3", "Qwen3-ASR 1.7B"]):
        end = wording.strip('"').removeprefix("...")
        assert told == [f"{next(p for p, text in scores[n] if text.endswith(end)):.2f}" for n in ("wv3", "qw3")]
    count = re.search(r"(\d+) places are marked", worksheet)[1]
    wrong, share = re.search(r"At least (\d+) words are wrong \((.*?)\)", read("demo/job/work/platform-check.txt")).groups()
    checked, voices, style = found["platform_check"], found["speakers"], found["final_style"]
    listed = re.findall(r"^\d\d:\d\d\.\d ", read("tests/golden/verify.txt"), flags=re.M)
    said = [
        f"{found['asr']['total']:.0f} seconds of model time",
        f"The draft with {count} marks in it.",
        f"where the worksheet now has {count}, and",
        f"where the check now says {share}.",
        f"`tlab verify` lists {len(listed)} places",
        f"finds at least {wrong} wrong words in it",
        f"Of the {checked['planted']} planted errors it shows {checked['found']}.",
        f"{voices['platform']['share']:.1%} in the platform's transcript, {voices['found']['share']:.1%} as the tool found the voices",
        "they make {}, {}, {} and {}.".format(*(v["errors"] for v in found["verbatim"].values())),
        f"{style['words_written_differently']} words in punctuation or capitals, and {style['paragraphs']['final']} paragraphs "
        f"where the key has {style['paragraphs']['key']}.",
    ]
    assert not [text for text in said if text not in page]


def bench(name="results"):
    return json.loads(read(f"bench/{name}.json"))


def test_readme_table_equals_the_results():
    demo, real = results(), bench("finished")
    jobs = [("Real call", real["minutes"], real["words"], real["errors"]["co2"], real["errors"]["finished"]),
            ("Demo call", demo["asr"]["audio_seconds"] / 60, demo["key_words"]["clean"],
             demo["clean"]["co2"]["errors"], demo["clean"]["final"]["errors"])]
    assert table(["", "Errors in the draft", "Errors in the finished text"], "README.md") == [
        [f"{name}, {minutes:.0f} minutes", *(f"{percent(n, words)} of the words" if n else "none" for n in errors)]
        for name, minutes, words, *errors in jobs]


def test_the_real_call_is_told_as_counted():
    real = bench("finished")
    errors, words, left = real["errors"], real["words"], real["errors"]["finished"]
    assert [r[1:] for r in table(["Text of the real call", "Word errors", "Rate"])] == [
        [str(errors[n]), percent(errors[n], words)] for n in ("co2", "pk3", "wv3", "qw3", "finished")]
    said = {
        "docs/demo.md": [f"put {real['put_right']} of the draft's errors right and made {real['made']} new ones",
                         f"For {real['left_where_no_model_is_right']} of the {left} none of the four models has"],
        "README.md": [f"Most of the {left} errors left in its {words:,} words"],
        "docs/limits.md": [f"still had {left} errors in {words:,} words"],
        "CHANGELOG.md": [f"{left} errors were left in {words:,} words, of {errors['co2']} in the draft"],
    }
    assert not [(page, text) for page, texts in said.items() for text in texts if text not in read(page)]


CHOOSING = "docs/choosing-the-models.md"
MODELS = {"co2": "Cohere Transcribe 2.0", "pk3": "Parakeet v3", "wv3": "Whisper large-v3", "qw3": "Qwen3-ASR 1.7B",
          "pk2": "Parakeet v2", "pku": "Parakeet Ultra", "wtu": "Whisper turbo", "ed2": "Edda v0.2 large"}


def percent(n, of):
    return f"{n / of:.1%}"


def test_model_table_equals_the_benchmark():
    rows = table(["Model", "Errors in the 22 calls", "Errors in the six long recordings", "Start of a word, middle error"], CHOOSING)
    found = bench()
    long = found["corrected"]
    want = [[MODELS[n], percent(m["errors"], found["words"]),
             percent(long["errors"][n], long["words"]) if n in long["errors"] else "not measured",
             "borrowed" if n == "qw3" else f"{found['times'][n]['median']:.2f} s"]
            for n, m in sorted(found["models"].items(), key=lambda x: (long["errors"].get(x[0], 1e9), x[1]["errors"]))]
    assert rows == want


def test_set_table_equals_the_benchmark():
    rows = table(["Set", "Errors in the draft", "Shared by all four", "Fewer than two others differ", "Places a minute"], CHOOSING)
    want = [[s["label"], *(str(s[k]) for k in ("draft", "shared", "unlisted", "two_a_minute"))]
            for s in bench()["sets"].values() if s["label"]]
    assert [[r[0].split(":")[0].lower(), *r[1:]] for r in rows] == [[w[0].lower(), *w[1:]] for w in want]


def test_dispute_table_equals_the_benchmark():
    rows = table(["Choose the wording", "Places", "Right"], CHOOSING)
    found = bench()["disputes"]
    want = [found["keep_the_draft"]] + [found["one_score"][n]["all"] for n in ("wv3", "wtu", "qw3")] + [found[k] for k in (
        "both_whispers_agree", "both_scores_agree", "both_scores_agree_by_3", "three_passes_against_one",
        "most_passes_and_both_scores", "most_passes_and_both_scores_by_3")]
    assert [r[1:] for r in rows] == [[str(w["places"]), f"{w['right'] / w['places']:.0%}"] for w in want]


def test_speaker_table_equals_the_benchmark():
    rows = table(["Calls", "Words with the right voice"], CHOOSING)
    found = bench("speakers")
    want = [found["used_to_choose_the_setting_mean"], found["fresh_mean"]]
    assert [r[1] for r in rows] == [f"{w:.1%}" for w in want]


def test_danish_table_equals_the_benchmark():
    rows = table(["Model", "Errors in Danish"], CHOOSING)
    found = bench()["danish"]
    assert rows == [[MODELS[n], percent(k, found["words"])] for n, k in sorted(found["errors"].items(), key=lambda x: x[1])]


def test_numbers_in_the_text_equal_the_benchmark():
    found, voices = bench(), bench("speakers")
    calls = {s["label"]: s["calls_where_ours_is"] for s in found["sets"].values() if s["label"]}
    old, ultra, turbo = (calls[n] for n in ("version 1.1", "Parakeet Ultra for v3", "Whisper turbo for large-v3"))
    ours, names = next(s for s in found["sets"].values() if s["label"] == "the four passes"), found["names"]
    fewer = [s for s in found["sets"].values() if s["shared"] < ours["shared"]]
    long, danish, left = found["corrected"], found["danish"], found["disputes"]["against_the_draft"]
    marked, places = long["list"]["errors"], long["list"]["places_an_hour"]
    caught, often = danish["list"]["errors"], danish["list"]["places_an_hour"]
    two, both, scores = left["two_other_passes"], left["two_other_passes_and_both_scores"], left["both_scores"]
    hundred = {n: 100 * k / danish["words"] for n, k in danish["errors"].items()}
    count = ["None", "One", "Two", "Three", "Four"][len(fewer)]

    def share(x):
        return f"{x['right'] / x['places']:.0%}"

    backed, agreed = share(found["disputes"]["both_scores_for_the_draft"]), long["all_four_agree"]
    hundredth, split = round(100 * agreed["wrong"] / agreed["words"]), found["disputes"]["scores_differ_draft"]
    assert hundredth == 1
    said = {
        "docs/limits.md": ["about one word in a hundred was wrong without any mark."],
        "src/transcript_lab/assets/instructions.md": ["About one word in a hundred is wrong there"],
        "docs/steps.md": [
            f"on [real calls](choosing-the-models.md#four-together) {100 - hundredth} words in a hundred.",
            f"the draft was right in {share(found['disputes']['keep_the_draft'])} of the disputed places",
            f"Where both scores choose the draft, it was right in {backed} of the places. Where both choose other words, "
            f"the draft was right in {scores['draft_right']} of {scores['places']} places and the other words in {scores['right']}.",
            f"The draft was right in {split['right']} of those {split['places']} places.",
        ],
        CHOOSING: [
            f"it makes {hundred['ed2']:.0f} mistakes in every hundred words, where Whisper makes {hundred['wv3']:.0f}, "
            f"Parakeet {hundred['pk3']:.0f} and Qwen {hundred['qw3']:.0f}.",
            f"{found['minutes']} minutes and {found['words']:,} words.",
            f"{long['minutes']:.0f} minutes and {long['words']:,} words.",
            f"it makes {100 * long['errors']['pk3'] / long['words']:.1f} errors in a hundred words",
            f"it made {100 * long['errors']['pk3-long'] / long['words']:.1f}:",
            f"make {len(found['sets'])} possible sets of four. {count} of them share a few errors fewer",
            f"{min(s['shared'] for s in fewer)} to {max(s['shared'] for s in fewer)}. All three do without Cohere Transcribe.",
            f"{min(s['two_a_minute'] for s in fewer)} to {max(s['two_a_minute'] for s in fewer)} places a minute "
            f"to look at instead of {ours['two_a_minute']}.",
            f"the draft is better in {old['draft']['better']} calls and worse in {old['draft']['worse']}.",
            f"fewer errors are shared by all four in {old['shared']['better']} calls, more in {old['shared']['worse']}.",
            f"or none, in {old['unlisted']['better']} calls, more in {old['unlisted']['worse']}.",
            f"{found['models']['pku']['errors']} and {found['models']['pk3']['errors']}, but it is the weaker partner",
            f"more errors are shared in {ultra['shared']['better']} calls and fewer in {ultra['shared']['worse']}.",
            f"in {turbo['shared']['better']} calls against {turbo['shared']['worse']}.",
            f"Parakeet was right in {share(left['only_pk3'])} of the places, Qwen in {share(left['only_qw3'])} "
            f"and Whisper in {share(left['only_wv3'])}.",
            f"has {long['errors']['co2']} errors. In {marked['another_pass_is_right']} of them another pass has the right words. "
            f"Of those, {marked['listed']} get a mark, {marked['listed'] / marked['another_pass_is_right']:.0%}.",
            f"it was {marked['two_or_more']}, {marked['two_or_more'] / marked['another_pass_is_right']:.0%}.",
            f"{places['listed']} places in an hour instead of {places['two']}.",
            f"there are {found['disputes']['keep_the_draft']['places']} places where the passes disagree",
            f"they were right in {two['right']} of {two['places']} places, and the draft in {two['draft_right']}.",
            f"it was {both['right']} of {both['places']}, and the draft {both['draft_right']}.",
            f"Where both choose it, it is right in {backed} of the places. Where both choose other words, "
            f"it is right in {scores['draft_right']} of {scores['places']}, and the other words in {scores['right']}.",
            f"the draft is right in {split['right']} of those {split['places']} places",
            f"all four agree on {agreed['words']:,} words, and {agreed['wrong']} of those are wrong, about one in a hundred.",
            f"with up to {max(c['voices'] for part in ('used_to_choose_the_setting', 'fresh') for c in voices[part])} voices.",
            f"Whisper writes the draft, and it has {danish['errors']['wv3']} errors. In {caught['another_pass_is_right']} of them another "
            f"model has the right words. Of those, {caught['listed']} get a mark, "
            f"{caught['listed'] / caught['another_pass_is_right']:.0%}.",
            f"That makes {often['listed']} places in an hour.",
            f"would find {caught['two_or_more']} of the errors, at {often['two']} places in an hour.",
            f"it wrote {names['right']['qw3-named']} of the {names['places']} names right, against {names['right']['qw3']} without.",
            f"{names['right']['qw3-crowded']} of {names['places']} names right, "
            f"{names['errors_in_all_words']['qw3-crowded']} errors in all, and {names['strangers_written']} words written",
        ],
        "CHANGELOG.md": [f"{marked['listed'] / marked['another_pass_is_right']:.0%} of the errors that another model had right get a mark. "
                         f"It was {marked['two_or_more'] / marked['another_pass_is_right']:.0%}."],
    }
    assert not [(page, text) for page, texts in said.items() for text in texts if text not in read(page)]
