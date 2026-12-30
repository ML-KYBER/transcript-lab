import subprocess
from types import SimpleNamespace

import pytest

from transcript_lab import finder, uninstall

BREW = {name: f"/opt/homebrew/Cellar/{name}/1/bin/{name}" for name in ("uv", "ffmpeg")}
OFF = "Transcript Lab is off this computer."


@pytest.fixture
def mac(tmp_path, monkeypatch):
    def answer(question):
        asked.append(question)
        if not answers:
            raise EOFError
        return answers.pop(0)

    def shell(name, words):
        place = {"PATH": f"{stand_ins}:/usr/bin:/bin", "REFUSED": " ".join(refused)}
        ran.extend(run(words, env=place, capture_output=True, text=True).stdout.splitlines())

    asked, answers, gone, ran, refused, run = [], [], [], [], [], subprocess.run
    stand_ins = tmp_path / "bin"
    stand_ins.mkdir()
    for name in ("uv", "brew"):
        (stand_ins / name).write_text(f'#!/bin/sh\necho {name} "$@"\n[ "$*" != "$REFUSED" ]\n', encoding="utf8")
        (stand_ins / name).chmod(0o755)
    tool, menu = tmp_path / "tools" / "transcript-lab", tmp_path / "Services" / "Transcribe.workflow"
    for path, text in ((tool / "uv-receipt.toml", "[tool]"), (menu / "Contents" / "document.wflow", "-m transcript_lab finder")):
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf8")
    models = SimpleNamespace(expected_freed_size=11e9, cache_dir=tmp_path / "hub", execute=lambda: gone.append("models"))
    monkeypatch.setattr(uninstall, "downloaded", lambda: models)
    monkeypatch.setattr(uninstall.sys, "prefix", str(tool))
    monkeypatch.setattr(uninstall.sys, "platform", "darwin")
    monkeypatch.setattr(uninstall.shutil, "which", BREW.get)
    monkeypatch.setattr(uninstall.os, "execvp", shell)
    monkeypatch.setattr(finder, "HOME", str(menu / "Contents"))
    monkeypatch.setattr(finder.subprocess, "run", lambda *args, **kwargs: None)
    monkeypatch.setattr("builtins.input", answer)
    return SimpleNamespace(asked=asked, answers=answers, gone=gone, ran=ran, refused=refused, tool=tool, menu=menu)


@pytest.mark.parametrize("answers", [["n"], [""], []])
def test_nothing_goes_without_a_yes(mac, answers, capsys):
    mac.answers += answers
    uninstall.main([])
    out = capsys.readouterr().out
    assert "11.0 GB  the speech models" in out and "Nothing was removed" in out
    assert mac.menu.exists() and not mac.gone and not mac.ran and len(mac.asked) == 1


def test_what_is_ours_goes_and_the_rest_stays(mac, capsys):
    mac.answers += ["y", "n"]
    uninstall.main([])
    assert mac.gone == ["models"] and not mac.menu.exists()
    assert mac.ran[:3] == ["uv tool uninstall transcript-lab", "", OFF] and "uv cache clean" in mac.ran[3]
    assert "uv and ffmpeg" in mac.asked[1]


def test_with_uv_and_ffmpeg(mac, monkeypatch, capsys):
    monkeypatch.setattr(uninstall, "downloaded", lambda: None)
    mac.answers += ["y", "yes"]
    uninstall.main([])
    assert "models" not in capsys.readouterr().out
    assert mac.ran[:-1] == ["uv tool uninstall transcript-lab", "uv cache clean", "uv python uninstall --all",
                            "brew uninstall uv", "brew uninstall ffmpeg", "", OFF]


def test_homebrew_keeps_what_another_program_needs(mac):
    mac.refused += ["uninstall uv"]
    mac.answers += ["y", "y"]
    uninstall.main([])
    assert mac.ran[3:-1] == ["brew uninstall uv", "brew uninstall ffmpeg", "", OFF]


def test_it_does_not_say_it_is_gone_when_it_is_not(mac):
    mac.refused += ["tool uninstall transcript-lab"]
    mac.answers += ["y", "y"]
    uninstall.main([])
    assert mac.ran == ["uv tool uninstall transcript-lab"]


def test_uv_stays_for_other_tools(mac):
    other = mac.tool.parent / "another-tool"
    other.mkdir()
    (other / "uv-receipt.toml").write_text("[tool]", encoding="utf8")
    mac.answers += ["y", "y"]
    uninstall.main([])
    assert "needed ffmpeg." in mac.asked[1]
    assert mac.ran[:4] == ["uv tool uninstall transcript-lab", "brew uninstall ffmpeg", "", OFF]


def test_somebody_elses_menu_item_and_ffmpeg_stay(mac, monkeypatch, capsys):
    (mac.menu / "Contents" / "document.wflow").write_text("something else", encoding="utf8")
    monkeypatch.setattr(uninstall.shutil, "which", {"uv": "/usr/local/bin/uv", "ffmpeg": None}.get)
    mac.answers += ["y"]
    uninstall.main([])
    out = capsys.readouterr().out
    assert "right-click" not in out and "download it again" in out and mac.menu.exists()
    assert len(mac.asked) == 1 and mac.ran[0] == "uv tool uninstall transcript-lab"


def test_a_copy_that_uv_did_not_install(mac, capsys):
    (mac.tool / "uv-receipt.toml").unlink()
    mac.answers += ["y"]
    uninstall.main([])
    assert mac.gone == ["models"] and not mac.ran and len(mac.asked) == 1
    assert "not installed with uv tool" in capsys.readouterr().out


def test_nothing_there(mac, monkeypatch, capsys):
    (mac.tool / "uv-receipt.toml").unlink()
    (mac.menu / "Contents" / "document.wflow").write_text("something else", encoding="utf8")
    monkeypatch.setattr(uninstall, "downloaded", lambda: None)
    uninstall.main([])
    assert "There is nothing to remove" in capsys.readouterr().out and not mac.asked


def test_only_our_models_go(tmp_path, monkeypatch):
    hub = pytest.importorskip("huggingface_hub")
    scan, cache = hub.scan_cache_dir, tmp_path / "hub"
    monkeypatch.setattr(hub, "scan_cache_dir", lambda: scan(cache))
    assert uninstall.downloaded() is None
    whole, half = sorted(uninstall.OURS)[:2]
    for k, name in enumerate((whole, half, "somebody/else")):
        repo = cache / ("models--" + name.replace("/", "--"))
        (repo / "blobs").mkdir(parents=True)
        (cache / ".locks" / repo.name).mkdir(parents=True)
        if name == half:
            (repo / "blobs" / "abc.incomplete").write_bytes(b"half")
            continue
        (repo / "blobs" / "abc").write_bytes(b"x" * 1000)
        version = repo / "snapshots" / (str(k) * 40)
        version.mkdir(parents=True)
        (version / "model.safetensors").symlink_to("../../blobs/abc")
    models = uninstall.downloaded()
    assert models.expected_freed_size == 1000
    uninstall.remove(models)
    assert [path.name for path in cache.rglob("models--*")] == ["models--somebody--else"] * 2
    assert (cache / "models--somebody--else" / "snapshots" / ("2" * 40) / "model.safetensors").read_bytes() == b"x" * 1000
