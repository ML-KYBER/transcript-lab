import re

import pytest

from transcript_lab import srt
from transcript_lab.passes import clock

TEXT = ("Good morning, everyone, and welcome to our presentation of the third quarter. Revenue grew 14% to 412 million euros, "
        "and we saw growth in both of our business areas, although the winter was mild. Thank you.")


def timed(text, step=0.35):
    return [{"w": w, "s": k * step, "e": k * step + step - 0.05} for k, w in enumerate(text.split())]


def test_a_subtitle_ends_where_the_sentence_or_the_clause_does():
    cues = [" ".join(w["w"] for w in c) for c in srt.split(timed(TEXT))]
    assert " ".join(cues) == TEXT
    assert all(len(c) <= 2 * srt.LINE for c in cues)
    assert all(re.search(r"[.,]$", c) for c in cues)


def test_no_line_is_too_long_and_no_name_is_cut_in_two():
    text = ("With me today are our CEO, Marcus Lindqvist, and our CFO, Helena Brandt. Order intake was 468 million euros, which gives a "
            "book-to-bill of 1.14, and the order backlog passed 1.24 billion euros for the first time.")
    broken = [line for c in srt.split(timed(text)) for line in srt.lines(" ".join(w["w"] for w in c))]
    assert " ".join(broken) == text and max(map(len, broken)) <= srt.LINE
    assert not [line for line in broken if re.search(r"(Marcus|Helena|\d)$", line)]


def test_a_line_breaks_before_a_joining_word_and_never_after_a_number():
    assert srt.lines("Revenue grew 14% to 412 million euros and we saw growth in both") == [
        "Revenue grew 14% to 412 million euros", "and we saw growth in both"]
    assert srt.lines("A short one.") == ["A short one."]
    assert srt.lines("My own | break") == ["My own", "break"]


def test_times_leave_a_gap_and_time_to_read():
    cues = [[{"s": 1.0, "e": 1.2}], [{"s": 5.0, "e": 7.0}], [{"s": 7.1, "e": 9.0}]]
    spans = [[round(x, 2) for x in span] for span in srt.times(cues)]
    assert spans == [[0.92, 2.12], [4.92, 6.98], [7.02, 9.3]]


@pytest.fixture
def job(make_work, tmp_path):
    work = make_work(co2=TEXT)
    (work / "final.txt").write_text(f"# Ada One\n{TEXT.removesuffix(' Thank you.')}\n\n# Bo Two\nThank you.\n", encoding="utf8")
    return work


def times_in(path):
    return re.findall(r"^(\S+) --> (\S+)$", path.read_text(encoding="utf8"), flags=re.M)


def test_the_files(job, capsys):
    srt.main([str(job)])
    text = (job / "subtitles.srt").read_text(encoding="utf8")
    assert text.startswith("1\n00:00:00,000 --> ")
    assert text.count("Thank you.") == 1
    assert (job / "subtitles.vtt").read_text(encoding="utf8").startswith("WEBVTT\n\n00:00:00.000 --> ")
    spans = [[clock(x.replace(",", ".")) for x in span] for span in times_in(job / "subtitles.srt")]
    assert all(a < b for a, b in spans) and all(a[1] < b[0] for a, b in zip(spans, spans[1:], strict=False))
    assert " ".join((job / "subtitles.txt").read_text(encoding="utf8").replace("|", " ").split()) == TEXT
    assert f"{len(spans)} subtitles -> " in capsys.readouterr().out


def test_a_translation_gets_the_same_times(job, tmp_path):
    srt.main([str(job)])
    count = len(times_in(job / "subtitles.srt"))
    (tmp_path / "danish.txt").write_text("\n".join(f"Linje {k}" for k in range(count)), encoding="utf8")
    srt.main([str(job), "--translation", str(tmp_path / "danish.txt")])
    assert times_in(tmp_path / "danish.srt") == times_in(job / "subtitles.srt")
    (tmp_path / "danish.txt").write_text("Linje 1", encoding="utf8")
    with pytest.raises(SystemExit, match=f"has 1 lines and there are {count} subtitles"):
        srt.main([str(job), "--translation", str(tmp_path / "danish.txt")])


def test_your_own_subtitles(job, tmp_path):
    (tmp_path / "own.txt").write_text("Good morning, everyone,|and welcome\nto our presentation of the third quarter.\n", encoding="utf8")
    srt.main([str(job), "--split", str(tmp_path / "own.txt")])
    assert (tmp_path / "own.srt").read_text(encoding="utf8").startswith(
        "1\n00:00:00,000 --> 00:00:04,880\nGood morning, everyone,\nand welcome\n\n2\n00:00:04,920 --> ")
