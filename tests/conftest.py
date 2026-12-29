import importlib.util
import json
import sys
import wave
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent


def load_hygiene():
    if "hygiene" not in sys.modules:
        spec = importlib.util.spec_from_file_location("hygiene", ROOT / "tools" / "hygiene.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules["hygiene"] = module
        spec.loader.exec_module(module)
    return sys.modules["hygiene"]


load_hygiene()


def write_pass(work, name, text):
    words = [{"w": w, "s": float(i), "e": i + 0.5, "p": 0.9} for i, w in enumerate(text.split())]
    data = {"name": name, "model": "made-up", "lang": "en", "secs": 0, "words": words, "sents": []}
    (work / f"pass_{name}.json").write_text(json.dumps(data), encoding="utf8")


def write_wav(work, samples, rate=16000):
    with wave.open(str(work / "audio16k.wav"), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.asarray(samples, dtype=np.int16).tobytes())


def paragraph(text, style="", bold=False):
    props = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    run = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return f"<w:p>{props}<w:r>{run}<w:t>{text}</w:t></w:r></w:p>"


def write_docx(path, paragraphs, extra=None):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document><w:body>{''.join(paragraphs)}<w:sectPr/></w:body></w:document>")
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return path


@pytest.fixture
def make_work(tmp_path):
    def make(**passes):
        work = tmp_path / "work"
        work.mkdir(exist_ok=True)
        for name, text in passes.items():
            write_pass(work, name, text)
        return work
    return make
