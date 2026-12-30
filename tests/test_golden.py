import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict

import pytest

from golden_cases import DEMO, GOLDEN, ROOT, cases, prepare, run, timeline
from transcript_lab import worksheet
from transcript_lab.cli import main
from transcript_lab.passes import clock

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


def copied(work, *without):
    shutil.copytree(WORK, work, ignore=shutil.ignore_patterns("._*", *without))
    return work


def test_the_stored_draft_and_worksheet_are_what_the_tool_writes(tmp_path):
    work = copied(tmp_path / "work", "draft.txt", "worksheet.md")
    worksheet.write(str(work))
    for name in ("draft.txt", "worksheet.md"):
        assert (work / name).read_text(encoding="utf8") == (WORK / name).read_text(encoding="utf8")


@pytest.fixture(scope="module")
def voices(tmp_path_factory):
    work, stretches = copied(tmp_path_factory.mktemp("voices") / "work", "speaker*"), defaultdict(list)
    for line in timeline()["lines"]:
        if line["end"] - line["start"] > 4 and len(stretches[line["name"]]) < 2:
            stretches[line["name"]].append(f"{line['start']}-{line['end']}")
    marked = [part for name, spans in stretches.items() for part in ("--speaker", f"{name}={','.join(spans)}")]
    with contextlib.redirect_stdout(io.StringIO()):
        main(["speakers", str(work), *marked])
    return work


def test_voices_learnt_from_marked_stretches_agree_with_the_stored_ones(voices):
    learnt, stored = (json.loads((work / "speakers.json").read_text(encoding="utf8"))["words"] for work in (voices, WORK))
    people = json.loads((DEMO / "results.json").read_text(encoding="utf8"))["speakers"]["found"]["people"]
    assert [w["w"] for w in learnt] == [w["w"] for w in stored]
    assert sum(a["sp"] == people[b["sp"]] for a, b in zip(learnt, stored, strict=True)) >= 0.98 * len(stored)


def test_acoustics_reads_zero_in_the_planted_silence(voices, capsys):
    for start, end in timeline()["planted_gate"]:
        main(["acoustics", str(voices), f"{start}-{end}"])
        rows = re.findall(r"^(\d\d:\d\d\.\d\d) +(\d+) ", capsys.readouterr().out, flags=re.M)
        inside = [int(rms) for t, rms in rows if start <= clock(t) <= end - 0.02]
        assert len(inside) > 10
        assert set(inside) == {0}


def test_scoring_gives_the_committed_results(tmp_path):
    out = tmp_path / "results.json"
    subprocess.run([sys.executable, str(DEMO / "score.py"), "--out", str(out)], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    assert json.loads(out.read_text(encoding="utf8")) == json.loads((DEMO / "results.json").read_text(encoding="utf8"))
