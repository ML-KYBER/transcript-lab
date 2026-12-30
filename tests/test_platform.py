import json

from conftest import ROOT, paragraph, write_docx
from transcript_lab.platform_check import report

SAID = "Good morning. We grew 14% to 412 million euros. We do not see a risk there. Thank you."


def written(tmp_path, *turns):
    paragraphs = []
    for name, span, *texts in turns:
        paragraphs += [paragraph(f"{name} ({span})", bold=True), *(paragraph(text) for text in texts)]
    return str(write_docx(tmp_path / "platform.docx", paragraphs))


def test_errors_by_kind(make_work, tmp_path):
    work = make_work(co2=SAID, pk3=SAID, wv3=SAID, qw3=SAID)
    docx = written(tmp_path, ("Ada One", "00:00-00:18", "Good morning. We grew 40% to 412 million euros.",
                              "We do see a risk there. It was a very good year indeed. Thank you."))
    out = "\n".join(report(str(work), docx))
    assert "Numbers (1)\n  00:04.0  40%  <-  14%" in out
    assert 'A "not" lost or added (1)\n  00:11.0  (nothing)  <-  not' in out
    assert "Words nobody said (1)" in out and "It was a very good year indeed." in out


def test_a_place_where_the_passes_disagree_too_is_not_counted(make_work, tmp_path):
    work = make_work(co2=SAID, pk3=SAID.replace("14%", "40%"), wv3=SAID.replace("14%", "50%"), qw3=SAID.replace("14%", "15%"))
    out = "\n".join(report(str(work), written(tmp_path, ("Ada One", "00:00-00:18", SAID.replace("14%", "16%")))))
    assert "At least 0 words are wrong" in out


def test_another_way_of_writing_is_no_error_and_only_the_wrong_words_count(make_work, tmp_path):
    said = "Revenue was 412 million. The report is due on the ninth of February. The rest comes in Q1 27."
    work = make_work(co2=said, pk3=said, wv3=said, qw3=said)
    told = "Revenue was therefore 412 million. The report is due on 9 February. The rest comes in Q1 2027."
    out = "\n".join(report(str(work), written(tmp_path, ("Ada One", "00:00-00:20", told))))
    assert "At least 1 words are wrong" in out and "Numbers" not in out
    assert "Written in another way, not counted (2)\n  00:09.0  9  <-  the ninth of" in out and "2027.  <-  27." in out
    assert "Other words (1)\n  00:02.0  therefore  <-  (nothing)   ...revenue was [] 412 million the report is..." in out


def test_the_demo_transcript_of_the_platform():
    out = "\n".join(report(str(ROOT / "demo" / "job" / "work"), str(ROOT / "demo" / "call" / "platform-transcript.docx")))
    planted = json.loads((ROOT / "demo" / "key" / "platform-errors.json").read_text(encoding="utf8"))
    assert planted
    for part in ("1.42  <-  1.24", "20%.  <-  12%.", "(nothing)  <-  not", "We are very pleased with this performance",
                 "One name for several voices (2)", "Paragraphs broken in the middle of a sentence (1)"):
        assert part in out
