import zipfile

import pytest

from conftest import ROOT, paragraph, write_docx
from transcript_lab import material


def test_every_name_in_the_fact_sheet_is_found():
    found = material.names([str(ROOT / "demo" / "call" / "lumavik-q3-2026-factsheet.md")])
    assert {"Lumavik", "Kestrana", "Gdansk", "Aalborg", "Ingrid Dahl", "Marcus Lindqvist", "Helena Brandt", "Tom Okafor",
            "Sara Whitfield", "Harbour Street Research", "Calder Finch"} <= set(found)
    assert len(found) <= material.MOST


def test_words_that_only_start_a_sentence_are_no_names(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("Growth was strong. The growth came from Bank of Aalborg in March.", encoding="utf8")
    assert material.names([str(path)]) == ["Bank of Aalborg"]


def test_word_and_powerpoint_files(tmp_path):
    word = write_docx(tmp_path / "report.docx", [paragraph("We met Ada One &amp; Co in Gdansk.")])
    slides = tmp_path / "slides.pptx"
    with zipfile.ZipFile(slides, "w") as z:
        z.writestr("ppt/slides/slide1.xml", "<a:p><a:t>Our plant in Aalborg</a:t></a:p><a:p><a:t>grows</a:t></a:p>")
        z.writestr("ppt/notesSlides/notesSlide1.xml", "<a:p><a:t>Secret Name</a:t></a:p>")
    found = material.names([str(word), str(slides)])
    assert "Aalborg" in found and "Gdansk" in found
    assert not any("Secret" in name for name in found)


def test_a_file_it_cannot_read(tmp_path):
    path = tmp_path / "picture.png"
    path.write_bytes(b"\x89PNG\xff\xfe\x00")
    with pytest.raises(SystemExit, match="--material reads .pdf, .docx, .pptx and plain text"):
        material.names([str(path)])
