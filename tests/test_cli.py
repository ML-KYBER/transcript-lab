import json
from types import SimpleNamespace

import pytest

from conftest import ROOT, write_wav
from transcript_lab import __version__, asr, passes, score, verify
from transcript_lab.cli import COMMANDS, main

JOB = ROOT / "demo" / "job"


@pytest.mark.parametrize("argv", [[], ["--help"], ["-h"], ["help"]])
def test_help(argv, capsys):
    assert main(argv) == 0
    out = capsys.readouterr().out
    assert all(name in out for name in COMMANDS)


def test_version(capsys):
    assert main(["--version"]) == 0
    assert capsys.readouterr().out == f"tlab {__version__}\n"


def test_unknown_command(capsys):
    assert main(["nonsense"]) == 2
    assert "unknown command 'nonsense'" in capsys.readouterr().err


@pytest.mark.parametrize("command", COMMANDS)
def test_command_help(command, capsys):
    with pytest.raises(SystemExit) as stop:
        main([command, "--help"])
    assert stop.value.code == 0
    assert f"usage: tlab {command}" in capsys.readouterr().out


def test_a_file_that_cannot_be_read(tmp_path):
    with pytest.raises(SystemExit, match="tlab text: .*missing.docx"):
        main(["text", str(tmp_path / "missing.docx")])
    note = tmp_path / "note.docx"
    note.write_text("plain text", encoding="utf8")
    with pytest.raises(SystemExit, match="tlab text: File is not a zip file"):
        main(["text", str(note)])


def test_asr_names_the_file_ffmpeg_could_not_read(tmp_path, monkeypatch):
    monkeypatch.setattr(asr.shutil, "which", lambda name: name)
    monkeypatch.setattr(asr.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=1))
    with pytest.raises(SystemExit, match="ffmpeg could not read call.mp3"):
        asr.to_wav("call.mp3", tmp_path)


def test_verify_needs_both_families(make_work, tmp_path):
    final = tmp_path / "final.txt"
    final.write_text("# Ada One\nGood morning.\n", encoding="utf8")
    with pytest.raises(SystemExit, match="one Parakeet and one Whisper pass, and there is only pk2, pk3"):
        verify.main([str(make_work(pk2="good morning", pk3="good morning")), str(final)])


def test_demo_walks_through_the_job_and_leaves_no_files(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    main(["demo"])
    out = capsys.readouterr().out
    assert [out.count(f"\ntlab {name}: ") for name in ("compare", "words", "acoustics", "verify")] == [1, 1, 1, 1]
    assert "reference pk2, 855 words" in out
    assert "851 words, 5 heard by no pass." in out
    assert not list(tmp_path.iterdir())


def forbidden(*args, **kwargs):
    raise AssertionError("a model was loaded")


@pytest.mark.parametrize(("jobs", "message"), [
    ([{"id": "long", "span": "00:00-00:31"}], "long: the clip is 31 s long"),
    ([{"id": "late", "span": "00:39-00:45"}], "late: 00:39.0-00:45.0 is outside the recording"),
    ([{"span": "00:01-00:02"}], "every job needs an id and a span"),
    ([{"id": "one", "start": 1}], "every job needs an id and a span"),
    ([{"id": "one", "span": "00:01-00:02"}, {"id": "one", "start": 3, "end": 4}], "two jobs have the same id"),
])
def test_score_checks_the_jobs_before_any_model_loads(jobs, message, tmp_path, monkeypatch):
    for name in ("whisper_pass", "parakeet_pass"):
        monkeypatch.setattr(score, name, forbidden)
    monkeypatch.setattr(score, "require_mlx", lambda: None)
    write_wav(tmp_path, [0] * 40 * score.SR)
    path = tmp_path / "jobs.json"
    path.write_text(json.dumps(jobs), encoding="utf8")
    with pytest.raises(SystemExit, match=message):
        score.main([str(tmp_path), str(path)])


def test_report_prints_stored_results(capsys):
    jobs = json.loads((JOB / "jobs.json").read_text(encoding="utf8"))
    results = json.loads((JOB / "work" / "scores_jobs.json").read_text(encoding="utf8"))
    score.report(jobs, results)
    out = capsys.readouterr().out
    for job in jobs:
        assert f"== {job['id']} " in out
        for scores in results[job["id"]]["scores"].values():
            assert all(candidate in out for _, candidate in scores)


@pytest.mark.parametrize(("module", "argv"), [(asr, ["audio.mp3", "work"]), (score, ["work", "jobs.json"])])
def test_clear_exit_without_the_model_libraries(module, argv, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(passes.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(SystemExit, match="needs an Apple Silicon Mac"):
        module.main(argv)
    assert not list(tmp_path.iterdir())
