import json
import shutil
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


def test_verify_needs_two_passes(make_work, tmp_path):
    final = tmp_path / "final.txt"
    final.write_text("# Ada One\nGood morning.\n", encoding="utf8")
    with pytest.raises(SystemExit, match="needs two passes to compare, and there is only co2"):
        verify.main([str(make_work(co2="good morning")), str(final)])


def test_verify_lists_what_the_first_two_passes_heard(make_work, tmp_path, capsys):
    final = tmp_path / "final.txt"
    final.write_text("# Ada One\nWe do see a risk.\n", encoding="utf8")
    said = "we do not see a risk"
    verify.main([str(make_work(co2=said, pk3=said, wv3="we do see a risk", qw3=said)), str(final)])
    assert "heard by both co2 and pk3 but left out" in (out := capsys.readouterr().out)
    assert "...we do [-not] see a risk..." in out


def test_verify_reads_numbers_in_words(make_work, tmp_path, capsys):
    final = tmp_path / "final.txt"
    final.write_text("# Someone\nIt grew 14% to 412 million, due on the 9th.\n", encoding="utf8")
    said = "it grew fourteen percent to four hundred and twelve million due on the ninth"
    verify.main([str(make_work(co2=said, pk3=said, wv3="it grew 40% to 412 million due on the 9th")), str(final)])
    out = capsys.readouterr().out
    assert "[" not in out
    assert out.endswith("11 words, 0 heard by no pass.\n")


def test_demo_walks_through_the_job_and_leaves_no_files(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    main(["demo"])
    out = capsys.readouterr().out
    assert [out.count(f"\ntlab {name}: ") for name in ("compare", "words", "acoustics", "verify")] == [1, 1, 1, 1]
    for name in ("compare", "verify"):
        assert (ROOT / "tests" / "golden" / f"{name}.txt").read_text(encoding="utf8").splitlines()[-1] in out
    assert not list(tmp_path.iterdir())


def fake_models(monkeypatch, text):
    result = [{"w": w, "s": 0.0, "e": 1.0, "p": 0.9} for w in text.split()], [{"s": 0.0, "e": 1.0, "text": text}]
    monkeypatch.setattr(asr, "require_mlx", lambda: None)
    monkeypatch.setattr(asr, "to_wav", lambda src, work: ("audio16k.wav", [0] * asr.SR))
    for name in ("run_cohere", "run_parakeet", "run_whisper", "run_qwen"):
        monkeypatch.setattr(asr, name, lambda *args: result)


def test_asr_makes_its_own_folder_and_a_draft(tmp_path, monkeypatch, capsys):
    fake_models(monkeypatch, "Good morning.")
    (tmp_path / "my call.mp3").touch()
    asr.main([str(tmp_path / "my call.mp3")])
    work = tmp_path / "my call-transcript"
    assert passes.names(work) == passes.ORDER
    assert passes.read_final(work / "draft.txt") == [{"sp": "Speaker", "paras": ["Good morning."]}]
    assert f"next:  tlab compare '{work}'" in capsys.readouterr().out


def test_asr_leaves_no_folder_for_a_name_that_is_wrong(tmp_path, monkeypatch):
    fake_models(monkeypatch, "Good morning.")
    with pytest.raises(SystemExit, match="there is no file .*cal.mp3"):
        asr.main([str(tmp_path / "cal.mp3")])
    assert not list(tmp_path.iterdir())


def test_cohere_only_runs_in_the_languages_it_knows(tmp_path, monkeypatch):
    fake_models(monkeypatch, "God morgen.")
    asr.main(["call.mp3", str(tmp_path / "work"), "--lang", "da"])
    assert passes.names(tmp_path / "work") == ["pk3", "wv3", "qw3"]


def test_a_pass_that_does_not_exist_is_refused_before_anything_runs(tmp_path, monkeypatch):
    fake_models(monkeypatch, "Good morning.")
    with pytest.raises(SystemExit, match="--only takes co2, pk3, wv3, qw3, not wtu"):
        asr.main(["call.mp3", str(tmp_path / "work"), "--only", "wtu"])
    assert not list(tmp_path.iterdir())


def test_draft_is_the_first_pass_whatever_ran_last(tmp_path, monkeypatch):
    shutil.copytree(JOB / "work", tmp_path / "work", ignore=shutil.ignore_patterns("audio16k.wav", "._*"))
    fake_models(monkeypatch, "Something else.")
    asr.main(["call.mp3", str(tmp_path / "work"), "--only", "qw3"])
    first = json.loads((JOB / "work" / "pass_co2.json").read_text(encoding="utf8"))["sents"]
    assert (tmp_path / "work" / "draft.txt").read_text(encoding="utf8").splitlines() == ["# Speaker", *(s["text"] for s in first)]


def test_draft_with_a_number_sign_stays_readable(tmp_path):
    sents = [{"text": "We are"}, {"text": "#1 in Europe."}, {"text": ""}]
    (tmp_path / "pass_co2.json").write_text(json.dumps({"sents": sents}), encoding="utf8")
    asr.write_draft(tmp_path)
    assert passes.read_final(tmp_path / "draft.txt")[0]["paras"] == ["We are #1 in Europe."]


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
    for name in ("cohere_pass", "parakeet_pass", "whisper_pass", "qwen_pass"):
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
