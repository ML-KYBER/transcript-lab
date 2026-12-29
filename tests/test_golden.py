import contextlib
import io
import json
import re
import shlex
import shutil
import subprocess
import sys
import zipfile

import pytest

from golden_cases import DEMO, GOLDEN, ROOT, cases, prepare, run, timeline
from transcript_lab.cli import main

WORK = DEMO / "job" / "work"


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return prepare(tmp_path_factory.mktemp("golden"))


@pytest.mark.parametrize("name", cases())
def test_output(name, folder):
    assert run(folder, cases()[name]) == (GOLDEN / f"{name}.txt").read_text(encoding="utf8")


def test_word_file_matches_the_committed_one(folder):
    run(folder, cases()["docx"])
    with zipfile.ZipFile(folder / "out.docx") as built, zipfile.ZipFile(DEMO / "job" / "final.docx") as stored:
        for part in ("word/document.xml", "docProps/core.xml"):
            assert built.read(part) == stored.read(part)


def label(command, work):
    shutil.copytree(WORK, work, ignore=shutil.ignore_patterns("speaker*", "._*"))
    text = (DEMO / "job" / command).read_text(encoding="utf8")
    argv = [str(work) if part == "work" else part for part in shlex.split(text)[1:]]
    with contextlib.redirect_stdout(io.StringIO()):
        main(argv)
    return work


@pytest.fixture(scope="module")
def voices(tmp_path_factory):
    return label("speakers-command.txt", tmp_path_factory.mktemp("voices") / "work")


def same_labels(work, stored):
    built = json.loads((work / "speakers.json").read_text(encoding="utf8"))["words"]
    stored = json.loads(stored.read_text(encoding="utf8"))["words"]
    assert [w["w"] for w in built] == [w["w"] for w in stored]
    return sum(a["sp"] == b["sp"] for a, b in zip(built, stored, strict=True)) / len(stored)


def test_speakers_agree_with_the_stored_labels(voices):
    assert same_labels(voices, WORK / "speakers.json") >= 0.99


def test_the_first_run_agrees_with_its_stored_labels(tmp_path):
    work = label("speakers-first-run.txt", tmp_path / "work")
    assert same_labels(work, DEMO / "job" / "speakers-first-run.json") >= 0.99


def test_acoustics_reads_zero_in_the_planted_silence(voices, capsys):
    for start, end in timeline()["planted_gate"]:
        main(["acoustics", str(voices), f"{start}-{end}"])
        rows = re.findall(r"^ *(\d+\.\d\d) +(\d+) ", capsys.readouterr().out, flags=re.M)
        inside = [int(rms) for t, rms in rows if start <= float(t) <= end - 0.02]
        assert len(inside) > 10
        assert set(inside) == {0}


def test_scoring_gives_the_committed_results(tmp_path):
    out = tmp_path / "results.json"
    subprocess.run([sys.executable, str(DEMO / "score.py"), "--out", str(out)], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    assert json.loads(out.read_text(encoding="utf8")) == json.loads((DEMO / "results.json").read_text(encoding="utf8"))
