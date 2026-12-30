import plistlib
import subprocess
from types import SimpleNamespace

import pytest

from transcript_lab import finder


@pytest.fixture
def ran(tmp_path, monkeypatch):
    def run(words, **kwargs):
        calls.append(words)
        return SimpleNamespace(returncode=int("broken.mp3" in words), stdout=answer[0], stderr="one\nffmpeg could not read broken.mp3\n")

    calls, answer = [], ["Danish\n"]
    monkeypatch.setattr(finder.sys, "platform", "darwin")
    monkeypatch.setattr(finder, "HOME", str(tmp_path / "Services" / "Transcribe.workflow" / "Contents"))
    monkeypatch.setattr(finder.subprocess, "run", run)
    monkeypatch.setattr(finder.subprocess, "Popen", lambda words, **kwargs: calls.append(words) or SimpleNamespace(wait=lambda: None))
    return SimpleNamespace(calls=calls, answer=answer, home=tmp_path / "Services" / "Transcribe.workflow")


def test_the_menu_item_runs_this_very_tool(ran, monkeypatch, capsys):
    monkeypatch.setenv("PATH", "/a folder/bin:/usr/bin")
    finder.main([])
    parts = {n: plistlib.loads((ran.home / "Contents" / n).read_bytes()) for n in finder.PARTS}
    assert parts["Info.plist"]["NSServices"][0]["NSMenuItem"] == {"default": "Transcribe"}
    line = parts["document.wflow"]["actions"][0]["action"]["ActionParameters"]["COMMAND_STRING"]
    assert line.startswith("export PATH='/a folder/bin:/usr/bin'\n") and line.endswith("-m transcript_lab finder \"$@\"")
    assert "choose Transcribe" in capsys.readouterr().out
    finder.main([])
    finder.main(["--remove"])
    assert not ran.home.exists()


def test_a_menu_item_of_somebody_else_stays(ran):
    (ran.home / "Contents").mkdir(parents=True)
    (ran.home / "Contents" / "document.wflow").write_text("something else", encoding="utf8")
    for argv in ([], ["--remove"]):
        with pytest.raises(SystemExit, match="not from this tool"):
            finder.main(argv)
    assert (ran.home / "Contents" / "document.wflow").read_text(encoding="utf8") == "something else"


def test_it_asks_the_language_and_opens_a_page_for_every_recording(ran):
    finder.main(["a call.mp3", "broken.mp3"])
    ours = [words[3:] for words in ran.calls if words[0] != "osascript"]
    assert ours == [["asr", "a call.mp3", "--lang", "da"], ["edit", "a call-transcript"], ["asr", "broken.mp3", "--lang", "da"]]
    told = [words[-1] for words in ran.calls if words[0] == "osascript"]
    assert "ffmpeg could not read broken.mp3" in told


def test_cancel_does_nothing(ran):
    ran.answer[0] = "\n"
    finder.main(["a call.mp3"])
    assert all(words[0] == "osascript" for words in ran.calls)


@pytest.mark.skipif(not finder.shutil.which("osacompile"), reason="AppleScript is only on a Mac")
@pytest.mark.parametrize("text", [finder.ASK, finder.TELL, finder.WARN])
def test_the_scripts_are_applescript(text, tmp_path):
    subprocess.run(["osacompile", "-e", text, "-o", str(tmp_path / "script.scpt")], check=True)
