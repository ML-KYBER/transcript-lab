import subprocess
from types import SimpleNamespace

import pytest

from transcript_lab import finder, uninstall

OFF = "Transcript Lab is off this computer."


@pytest.fixture
def mac(tmp_path, monkeypatch):
    def answer(question):
        asked.append(question)
        if not answers:
            raise EOFError
        return answers.pop(0)

    def shell(name, words):
        place = {"PATH": f"{stand_in.parent}:/usr/bin:/bin", "REFUSED": " ".join(refused) or "nothing"}
        ran.extend(run(words, env=place, capture_output=True, text=True).stdout.splitlines())

    asked, answers, gone, ran, refused, run = [], [], [], [], [], subprocess.run
    stand_in, tool, menu = tmp_path / "bin" / "uv", tmp_path / "tools" / "transcript-lab", tmp_path / "Services" / "Transcribe.workflow"
    for path, text in ((stand_in, '#!/bin/sh\necho uv "$@"\ncase "$*" in "$REFUSED"*) exit 1 ;; esac\n'),
                       (tool / "uv-receipt.toml", "[tool]"), (menu / "Contents" / "document.wflow", "-m transcript_lab finder")):
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf8")
    stand_in.chmod(0o755)
    models = SimpleNamespace(expected_freed_size=11e9, cache_dir=tmp_path / "hub", execute=lambda: gone.append("models"))
    monkeypatch.setattr(uninstall, "downloaded", lambda: models)
    monkeypatch.setattr(uninstall.sys, "prefix", str(tool))
    monkeypatch.setattr(uninstall.sys, "platform", "darwin")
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
    assert "11.0 GB  the speech models" in out and "has to download it again" in out and "Nothing was removed" in out
    assert mac.menu.exists() and not mac.gone and not mac.ran and len(mac.asked) == 1


def test_what_is_ours_goes_and_the_rest_stays(mac, capsys):
    mac.answers += ["y"]
    uninstall.main([])
    assert "so do uv and ffmpeg" in capsys.readouterr().out
    assert mac.gone == ["models"] and not mac.menu.exists() and len(mac.asked) == 1
    assert mac.ran[0] == "uv tool uninstall transcript-lab" and mac.ran[2:-1] == ["uv cache prune", "", OFF]
    assert mac.ran[1].startswith("uv cache clean ") and "pytest" in mac.ran[1].split()


def test_when_uvs_store_is_in_use(mac):
    mac.refused += ["cache clean"]
    mac.answers += ["y"]
    uninstall.main([])
    assert "uv cache prune" not in mac.ran and "removes them later: uv cache clean" in mac.ran[3] and mac.ran[-2] == OFF


def test_it_does_not_say_it_is_gone_when_it_is_not(mac):
    mac.refused += ["tool uninstall"]
    mac.answers += ["y"]
    uninstall.main([])
    assert mac.ran == ["uv tool uninstall transcript-lab"]


def test_somebody_elses_menu_item_stays(mac, monkeypatch, capsys):
    (mac.menu / "Contents" / "document.wflow").write_text("something else", encoding="utf8")
    monkeypatch.setattr(uninstall, "downloaded", lambda: None)
    mac.answers += ["y"]
    uninstall.main([])
    out = capsys.readouterr().out
    assert "right-click" not in out and "models" not in out
    assert mac.menu.exists() and mac.ran[0] == "uv tool uninstall transcript-lab"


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
