import base64
import json
import re

import pytest

from conftest import write_wav
from transcript_lab import page


@pytest.fixture
def job(make_work, monkeypatch):
    work = make_work(co2="Good morning. Is 3 < 4? Thank you.")
    write_wav(work, [0] * 16000)
    (work / "final.txt").write_text("# Ada </script> One\nGood morning.\n\nIs 3 < 4?\n\n# Bo Two\nThank you.\n", encoding="utf8")
    monkeypatch.setattr(page, "ffmpeg", lambda *args: open(args[-1], "wb").write(b"sound"))
    return work


def part(text, name):
    return re.search(rf'<script type="[^"]+" id="{name}">(.*?)</script>', text, flags=re.S)[1]


def test_one_file_with_the_text_and_the_sound(job, capsys):
    page.main([str(job), "--title", "A & B"])
    text = (job / "final.html").read_text(encoding="utf8")
    assert text.count("A &amp; B") == 2
    turns = json.loads(part(text, "turns"))
    assert [t["sp"] for t in turns] == ["Ada </script> One", "Bo Two"]
    assert turns[0]["paras"] == [[["Good", 0.0], ["morning.", 1.0]], [["Is", 2.0], ["3", 3.0], ["<", 4.0], ["4?", 5.0]]]
    assert base64.b64decode(part(text, "data")) == b"sound"
    assert "{{" not in text
    assert "8 words and the sound" in capsys.readouterr().out


def test_it_loads_nothing_from_elsewhere(job):
    page.main([str(job)])
    text = (job / "final.html").read_text(encoding="utf8")
    assert "default-src 'none'" in text
    assert not re.search(r"(?:src|href)\s*=\s*[\"']?(?:https?:)?//|url\(|@import|fetch\(", text)


def test_the_title_comes_from_the_folder():
    assert page.title_of("calls/my call-transcript") == "my call"
