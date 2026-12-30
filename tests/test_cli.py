import json
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from conftest import ROOT, write_wav
from transcript_lab import __version__, asr, demo, passes, score, speakers, verify, worksheet
from transcript_lab.cli import COMMANDS, main
from transcript_lab.models import MODELS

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
    monkeypatch.setattr(passes.shutil, "which", lambda name: name)
    monkeypatch.setattr(passes.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=1))
    with pytest.raises(SystemExit, match="ffmpeg could not read call.mp3"):
        asr.to_wav("call.mp3", tmp_path)


def test_verify_after_a_quick_run(make_work, tmp_path, capsys):
    final = tmp_path / "final.txt"
    final.write_text("# Ada One\nGood evening.\n", encoding="utf8")
    verify.main([str(make_work(co2="good morning")), str(final)])
    out = capsys.readouterr().out
    assert "...good [evening] ..." in out
    assert "heard by both" not in out and "one pass only" not in out
    with pytest.raises(SystemExit, match="there is no pass pk3, only co2"):
        verify.main([str(tmp_path / "work"), str(final), "--pair", "co2,pk3"])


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
    main(["demo", "--terminal"])
    out = capsys.readouterr().out
    assert [out.count(f"\ntlab {name}: ") for name in ("compare", "words", "acoustics", "verify")] == [1, 1, 1, 1]
    for name, total in (("compare", "reference co2, "), ("verify", " heard by no pass.")):
        golden = (ROOT / "tests" / "golden" / f"{name}.txt").read_text(encoding="utf8").splitlines()
        assert [line for line in golden if total in line and line in out]
    assert not list(tmp_path.iterdir())


def test_demo_opens_the_page_on_a_copy_of_the_call(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(demo.edit, "show", lambda job, note: seen.append((job.data(), job.work)))
    seen = []
    main(["demo"])
    [(data, work)] = seen
    assert data["title"] == demo.NAME and data["marks"] and data["state"] is None
    assert not Path(work).exists() and not list(tmp_path.iterdir())


def fake_models(monkeypatch, text, voices=1):
    def heard(*args):
        ran.append(args[0])
        words = [{"w": w, "s": float(k), "e": k + 0.8, "p": 0.9} for k, w in enumerate(text.split())]
        return words, [{"s": 0.0, "e": 1.0, "text": text}]

    def scores(audio):
        ran.append("voices")
        L = np.full((voices, len(text.split()) * 100), -9.0)
        for k in range(L.shape[1]):
            L[k // 100 * voices // len(text.split()), k] = 9.0
        return L, np.ones(L.shape[1], bool)

    ran = []
    monkeypatch.setattr(asr, "require_mlx", lambda: None)
    monkeypatch.setattr(speakers, "require_mlx", lambda: None)
    monkeypatch.setattr(asr, "stay_awake", lambda: None)
    monkeypatch.setattr(asr, "to_wav", lambda src, work: [0] * asr.SR)
    monkeypatch.setattr(speakers, "frame_scores", scores)
    for name in ("run_cohere", "run_edda", "run_parakeet", "run_whisper", "run_qwen"):
        monkeypatch.setattr(asr, name, heard)
    return ran


def test_asr_makes_its_own_folder_with_a_draft_and_a_worksheet(tmp_path, monkeypatch, capsys):
    fake_models(monkeypatch, "Good morning. Thank you.", voices=2)
    (tmp_path / "my call.mp3").touch()
    asr.main([str(tmp_path / "my call.mp3")])
    work = tmp_path / "my call-transcript"
    assert passes.names(work) == ["co2", "pk3", "wv3", "qw3"]
    assert passes.read_final(work / "draft.txt") == [{"sp": "Speaker 1", "paras": ["Good morning."]},
                                                     {"sp": "Speaker 2", "paras": ["Thank you."]}]
    assert "## Speaker 2, 00:02.0\n\nThank you." in (work / "worksheet.md").read_text(encoding="utf8")
    assert (work / "instructions.md").exists()
    assert f"next: tlab edit '{work}'" in capsys.readouterr().out


def test_asr_leaves_no_folder_for_a_name_that_is_wrong(tmp_path, monkeypatch):
    fake_models(monkeypatch, "Good morning.")
    with pytest.raises(SystemExit, match="there is no file .*cal.mp3"):
        asr.main([str(tmp_path / "cal.mp3")])
    assert not list(tmp_path.iterdir())


def test_what_is_there_is_not_done_again(tmp_path, monkeypatch):
    ran, call = fake_models(monkeypatch, "Good morning."), ["call.mp3", str(tmp_path / "work")]
    asr.main([*call, "--quick"])
    assert ran == [MODELS["co2"], "voices"]
    asr.main(call)
    assert ran[2:] == [MODELS["pk3"], MODELS["wv3"], MODELS["qw3"]]
    asr.main(call)
    assert len(ran) == 5
    asr.main([*call, "--prompt", "Ada One"])
    assert ran[5:] == [MODELS["wv3"], MODELS["qw3"]]
    asr.main(call)
    assert len(ran) == 7
    asr.main([*call, "--only", "co2"])
    assert ran[7:] == [MODELS["co2"]]


def test_the_folder_of_another_recording_is_refused(tmp_path, monkeypatch, make_work):
    work = make_work(co2="good morning")
    write_wav(work, [0] * 1600)
    monkeypatch.setattr(asr, "ffmpeg", lambda *args: (work / "audio16k.new.wav").write_bytes(audio))
    audio = (work / "audio16k.wav").read_bytes()
    assert len(asr.to_wav("call.mp3", work)) == 1600
    write_wav(work, [0] * 3200)
    with pytest.raises(SystemExit, match="holds the passes of another recording"):
        asr.to_wav("call.mp3", work)
    assert len(passes.read_wav(work)) == 3200 and not (work / "audio16k.new.wav").exists()


def test_which_passes_run_for_a_language(tmp_path, monkeypatch):
    fake_models(monkeypatch, "God morgen.")
    asr.main(["call.mp3", str(tmp_path / "danish"), "--lang", "da"])
    assert passes.names(tmp_path / "danish") == ["wv3", "ed2", "pk3", "qw3"]
    asr.main(["call.mp3", str(tmp_path / "danish")])
    assert passes.names(tmp_path / "danish") == ["wv3", "ed2", "pk3", "qw3"]
    asr.main(["call.mp3", str(tmp_path / "swedish"), "--lang", "sv"])
    assert passes.names(tmp_path / "swedish") == ["wv3", "pk3", "qw3"]


def test_a_call_that_was_run_in_the_wrong_language_starts_over(tmp_path, monkeypatch, capsys):
    ran, call = fake_models(monkeypatch, "God morgen."), ["call.mp3", str(tmp_path / "work")]
    asr.main(call)
    ran.clear()
    asr.main([*call, "--lang", "da"])
    assert ran == [*(MODELS[name] for name in ("wv3", "ed2", "pk3", "qw3")), "voices"]
    assert passes.names(tmp_path / "work") == ["wv3", "ed2", "pk3", "qw3"]
    assert "co2: was in en, taken out" in capsys.readouterr().out
    assert asr.language_of(tmp_path / "work") == "da" and asr.language_of(tmp_path) == "en"


def test_the_mac_stays_awake_while_asr_works(monkeypatch):
    started = []
    monkeypatch.setattr(asr.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(asr.subprocess, "Popen", started.append)
    asr.stay_awake()
    assert started == [["caffeinate", "-i", "-w", str(os.getpid())]]
    monkeypatch.setattr(asr.shutil, "which", lambda name: None)
    asr.stay_awake()
    assert len(started) == 1


def test_a_recording_without_speech_says_so(tmp_path, monkeypatch):
    fake_models(monkeypatch, "")
    with pytest.raises(SystemExit, match="no speech was heard in this recording"):
        asr.main(["call.mp3", str(tmp_path / "work")])


def test_the_names_in_the_material_reach_the_models(tmp_path, monkeypatch, capsys):
    fake_models(monkeypatch, "Good morning.")
    (tmp_path / "names.txt").write_text("Our plant in Aalborg\nAda One", encoding="utf8")
    asr.main(["call.mp3", str(tmp_path / "work"), "--material", str(tmp_path / "names.txt"), "--prompt", "EBITDA"])
    given = json.loads((tmp_path / "work" / "pass_qw3.json").read_text(encoding="utf8"))["prompt"]
    assert given.startswith("EBITDA, ") and {"Aalborg", "Ada One"} <= set(given.split(", "))
    assert "names from the material" in capsys.readouterr().out


def test_a_pass_that_does_not_exist_is_refused_before_anything_runs(tmp_path, monkeypatch):
    fake_models(monkeypatch, "Good morning.")
    with pytest.raises(SystemExit, match="--only takes co2, ed2, pk3, wv3, qw3, not wtu"):
        asr.main(["call.mp3", str(tmp_path / "work"), "--only", "wtu"])
    assert not list(tmp_path.iterdir())


def test_draft_with_a_number_sign_stays_readable(make_work):
    work = make_work(co2="We are #1 in Europe. #2 is far behind.")
    worksheet.write(work)
    assert passes.read_final(work / "draft.txt")[0]["paras"] == ["We are #1 in Europe. #2 is far behind."]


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
    for name in ("first_pass", "parakeet_pass", "whisper_pass", "qwen_pass"):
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
