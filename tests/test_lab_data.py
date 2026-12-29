import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KEYS = {"final", "key", "meta", "passes", "peaks", "pitch", "platform", "regions", "results", "scores", "silence", "turns", "voice"}


def parse(text):
    assert text.startswith("window.LAB = ") and text.endswith(";\n")
    return json.loads(text.removeprefix("window.LAB = ").removesuffix(";\n"))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("lab") / "data.js"
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_lab_data.py"), "--out", str(out)], check=True, cwd=ROOT)
    return out.read_text(encoding="utf8")


def test_keys(built):
    data = parse(built)
    assert set(data) == KEYS
    assert data["passes"] and data["regions"] and data["final"] and data["platform"]["turns"]
    assert {p["name"] for p in data["meta"]["speakers"]} >= {t["sp"] for t in data["turns"]}
    words = [w["s"] for t in data["final"] for p in t["paras"] for w in p]
    assert words == sorted(words)


def test_committed_data_is_current(built):
    assert (ROOT / "lab" / "data.js").read_text(encoding="utf8") == built, "run python tools/build_lab_data.py"
