import pytest

from conftest import paragraph, write_docx
from transcript_lab.passes import norm, platform_words, read_final, ts, window


@pytest.mark.parametrize(("text", "words"), [
    ("Uh, um, we erm grew.", "we grew"),
    ("Alright, OK, a favour", "all right okay a favor"),
    ("We realised it, toward May", "we realized it towards may"),
    ("12% or 12 per cent", "12 percent or 12 percent"),
    ("$32 million", "32 million"),
    ("1,240,000 and 1.24", "1240000 and 1.24"),
    ("year-on-year, 14-15", "year on year 14-15"),
    ("the Q&A, the Q and A, the QA, the Q <unk> A", "the qanda the qanda the qanda the qanda"),
    ("\"Right.\" 'So'", "right so"),
])
def test_norm(text, words):
    assert norm(text) == words.split()


def test_read_final(tmp_path):
    path = tmp_path / "final.txt"
    path.write_text("ignored\n\n# Ada One\nfirst line\nsame paragraph\n\nsecond\n\n\n# Bo Two\nlast\n", encoding="utf8")
    assert read_final(path) == [{"sp": "Ada One", "paras": ["first line same paragraph", "second"]}, {"sp": "Bo Two", "paras": ["last"]}]


@pytest.mark.parametrize(("spec", "span"), [
    ("01:30-02:00.5", (90.0, 120.5)),
    ("1:00:05-1:01:00", (3605.0, 3660.0)),
    ("12.5-40", (12.5, 40.0)),
])
def test_window(spec, span):
    assert window(spec) == span


def test_ts():
    assert ts(0) == "00:00.0"
    assert ts(65.25) == "01:05.2"
    assert ts(3600) == "60:00.0"


def test_platform_words_skips_headings_and_labels(tmp_path):
    path = write_docx(tmp_path / "p.docx", [
        paragraph("Transcript of a call", style="Heading1"),
        paragraph("Ada One (00:01-00:09)", bold=True),
        paragraph("Good morning."),
        paragraph("Bo Two (1:00:01 - 1:00:09)", bold=True),
        paragraph("Thank you &amp; welcome"),
        paragraph("Bold words stay", bold=True),
    ])
    assert [w["n"] for w in platform_words(path)] == "good morning thank you welcome bold words stay".split()
