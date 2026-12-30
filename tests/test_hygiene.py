import subprocess

import pytest

from conftest import load_hygiene

hygiene = load_hygiene()
DASH = "\u2014"
HOME = "/" + "Users/someone/file"
TOKEN = "gh" + "p_" + "a1" * 18


def found(name, text):
    return [what for _, what in hygiene.check_text(name, text)]


@pytest.mark.parametrize(("name", "text", "what"), [
    ("a.md", f"one {DASH} two", "em dash"),
    ("a.md", "## " + "ALL CAPITALS", "all-capitals heading"),
    ("a.py", "x = 1  # note", "comment"),
    ("a.py", 'def f():\n    """Note."""\n', "docstring"),
    ("a.js", "const x = 1; // note", "comment"),
    ("a.js", "const x = `a ${ b /* note */ } c`;", "comment"),
    ("a.css", "a { color: red } /* note */", "comment"),
    ("a.html", "<p></p><!" + "-- note -->", "HTML comment"),
    ("a.html", "<script>\n// note\n</script>", "comment"),
    ("a.yml", "a: 1  # note", "comment"),
    ("a.yml", "run: |\n  # note\n  true\n", "comment"),
    ("a.sh", "#!/bin/sh\necho 1 # note", "comment"),
    ("a.md", f"see {HOME}", "machine path"),
    ("lab/data.js", f'x = "{HOME}"', "machine path"),
    ("a.json", f'{{"k": "{TOKEN}"}}', "looks like a key or token"),
])
def test_finds(name, text, what):
    assert found(name, text) == [what]


@pytest.mark.parametrize(("name", "text"), [
    ("a.py", '#!/usr/bin/env python3\nx = "# not a comment"\n'),
    ("a.js", "const a = 'http://x', b = `//${a}/*`, c = /\\/\\/[/*]/g, d = 4 / 2 / 1;"),
    ("a.css", 'a { background: url("http://x/*") }'),
    ("a.yml", "a: \"# no\"\nb: it's#no\n"),
    ("a.sh", '#!/usr/bin/env bash\necho "# no" ${#x} $#\n'),
    ("a.md", "`<!" + "-- shown -->`\n"),
    ("a.html", '<script type="text/plain">AAAA//AAAA</script>'),
    ("lab/data.js", f"window.X = '{DASH}'; // generated"),
])
def test_accepts(name, text):
    assert found(name, text) == []


def test_files(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "used.png").write_bytes(b"\0")
    (tmp_path / "docs" / "unused.png").write_bytes(b"\0")
    (tmp_path / "docs" / "a.md").write_text('<img srcset="used.png 2x">\n', encoding="utf8")
    (tmp_path / "large.bin").write_bytes(b"\0" * (hygiene.MAX_BYTES + 1))
    (tmp_path / "link").symlink_to("docs/a.md")
    assert sorted((name, what) for name, _, what in hygiene.check(tmp_path)) == [
        ("docs/unused.png", "no page uses this picture or film"),
        ("large.bin", "larger than 12 MB"),
        ("link", "symbolic link"),
    ]
