import json

import pytest

from conftest import ROOT
from transcript_lab import __version__, asr, passes, score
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


def forbidden(*args, **kwargs):
    raise AssertionError("a model or the audio was loaded")


def test_score_refuses_a_long_clip_before_any_model_loads(tmp_path, monkeypatch):
    for name in ("whisper_pass", "parakeet_pass", "read_wav"):
        monkeypatch.setattr(score, name, forbidden)
    monkeypatch.setattr(score, "require_mlx", lambda: None)
    jobs = tmp_path / "jobs.json"
    jobs.write_text(json.dumps([{"id": "long", "span": "00:00-00:31", "candidates": []}]), encoding="utf8")
    with pytest.raises(SystemExit, match="long: the clip is 31 s long"):
        score.main([str(tmp_path), str(jobs)])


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
