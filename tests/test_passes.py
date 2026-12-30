import zipfile

import pytest

from conftest import paragraph, write_docx
from transcript_lab.passes import document_xml, in_digits, inside, names, norm, platform_words, read_final, read_wav, spoken, ts, window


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


@pytest.mark.parametrize(("words", "digits"), [
    ("four hundred and twelve million", "412 million"),
    ("a hundred, one hundred and eighty, fifteen hundred", "100, 180, 1500"),
    ("twelve thousand five hundred", "12,500"),
    ("a quarter of a thousand, three hundred thousand", "a quarter of 1000, 300,000"),
    ("one point five eight to sixty-one point eight", "1.58 to 61.8"),
    ("two thousand and twenty-five, twenty twenty-five, nineteen ninety-nine", "2025, 2025, 1999"),
    ("the ninth, the twenty-first, the twelfth, the thirtieth", "the 9th, the 21st, the 12th, the 30th"),
    ("two or three percent", "2 or 3%"),
    ("ten to fifteen, forty-five, fifty", "10 to 15, 45, 50"),
    ("femogtyve, toogfyrre procent, halvtreds, tolv", "25, 42%, 50, 12"),
    ("tre hundrede og femogtyve millioner kroner", "325 mio. kr."),
    ("to tusind og femogtyve, fire hundrede kroner, et tusind", "2025, 400 kr., 1000"),
    ("seks komma fem procent", "6,5 pct."),
])
def test_a_number_in_words_is_the_same_as_in_digits(words, digits):
    assert in_digits(" ".join(norm(words))) == in_digits(" ".join(norm(digits)))


@pytest.mark.parametrize(("one", "other", "same"), [
    ("the Q and A.", "the Q&A.", True), ("in Q four", "in Q4", True), ("COVID nineteen", "COVID-19", True), ("FY twenty-two", "FY22", True),
    ("Q1 27", "Q127.", True), ("Q one '27", "Q1-27", True), ("Q1 27", "Q1 28", False), ("Q1 27", "Q1 2027", False),
    ("minimising utilisation", "minimizing utilization", True), ("the rise", "the rice", False),
    ("syv og tyve milliarder pr. år og så videre", "27 mia. per år osv.", True),
    ("Q four", "Q3", False), ("grew 14", "grew 40", False), ("may be", "maybe", False),
])
def test_two_ways_of_writing_are_no_difference(one, other, same):
    assert (spoken(" ".join(norm(one))) == spoken(" ".join(norm(other)))) is same


@pytest.mark.parametrize(("one", "other"), [
    ("one point four two", "1.24"), ("fourteen", "40"), ("fifteen", "fifty"), ("four hundred", "401"), ("twenty twenty", "2021"),
    ("tretten", "tredive"), ("to", "two"), ("fire", "four"), ("treogtyve", "32"),
])
def test_two_numbers_stay_two(one, other):
    assert in_digits(" ".join(norm(one))) != in_digits(" ".join(norm(other)))


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_read_final(encoding, tmp_path):
    path = tmp_path / "final.txt"
    path.write_text("# Ada One\nfirst line\nsame paragraph\n\nsecond\n\n\n# Bo Two\nlast\n", encoding=encoding)
    assert read_final(path) == [{"sp": "Ada One", "paras": ["first line same paragraph", "second"]}, {"sp": "Bo Two", "paras": ["last"]}]


@pytest.mark.parametrize(("text", "message"), [
    ("Hello.\n\n# Ada One\nHello.\n", "line 1: text before the first speaker line"),
    ("# Ada One\nHello.\n\n#Bo Two\nHi.\n", "line 4: a speaker line needs a space"),
    ("\n\n", "no speaker line"),
])
def test_read_final_says_what_is_wrong(text, message, tmp_path):
    path = tmp_path / "final.txt"
    path.write_text(text, encoding="utf8")
    with pytest.raises(SystemExit, match=message):
        read_final(path)


@pytest.mark.parametrize(("spec", "span"), [
    ("01:30-02:00.5", (90.0, 120.5)),
    ("1:00:05-1:01:00", (3605.0, 3660.0)),
    ("12.5-40", (12.5, 40.0)),
])
def test_window(spec, span):
    assert window(spec) == span


@pytest.mark.parametrize(("spec", "message"), [
    ("01:30", "write it as mm:ss-mm:ss"),
    ("1-2-3", "write it as mm:ss-mm:ss"),
    ("start-end", "write it as mm:ss-mm:ss"),
    ("02:00-01:00", "the end must come after the start"),
])
def test_window_says_what_is_wrong(spec, message):
    with pytest.raises(SystemExit, match=message):
        window(spec)


def test_inside():
    assert inside((2.0, 5.0), 10.0) == (2.0, 5.0)
    assert inside((8.0, 10.5), 10.0) == (8.0, 10.0)
    for span in ((8.0, 12.0), (10.0, 10.5)):
        with pytest.raises(SystemExit, match="Ada: .* is outside the recording, which ends at 00:10.0"):
            inside(span, 10.0, "Ada: ")


@pytest.mark.parametrize(("read", "missing"), [(names, "no pass_"), (read_wav, "no audio16k.wav")])
def test_an_empty_work_folder_is_named(read, missing, tmp_path):
    with pytest.raises(SystemExit, match=missing):
        read(tmp_path)


def test_a_zip_that_is_no_word_file(tmp_path):
    path = tmp_path / "book.xlsx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", "<workbook/>")
    with pytest.raises(SystemExit, match="is not a Word file"):
        document_xml(path)


def test_ts():
    assert ts(0) == "00:00.0"
    assert ts(65.25) == "01:05.2"
    assert ts(3600) == "60:00.0"
    assert ts(59.97) == "01:00.0"
    assert ts(169.485, 3) == "02:49.485"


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
