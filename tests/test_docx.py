import re
import zipfile
from pathlib import Path

import pytest

from conftest import paragraph, write_docx
from transcript_lab import docx
from transcript_lab.passes import TEMPLATE


def test_mmss():
    assert docx.mmss(0) == "00:00"
    assert docx.mmss(65.9) == "01:05"
    assert docx.mmss(3599.9) == "59:59"
    assert docx.mmss(3661) == "1:01:01"


@pytest.fixture
def job(make_work, tmp_path):
    work = make_work(co2="good morning everyone thank you")
    final = tmp_path / "final.txt"
    final.write_text("# Ada One\nGood morning, everyone.\n\n# Bo Two\nThank you.\n", encoding="utf8")
    return [str(work), str(final), str(tmp_path / "out.docx")]


def parts(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def heading(xml):
    return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", xml[:xml.index("</w:p>")]))


def test_title_in_heading_and_properties(job):
    docx.main([*job, "--title", "A & B"])
    built, template = parts(job[2]), parts(TEMPLATE)
    document = built["word/document.xml"].decode("utf8")
    assert heading(document) == 'Transcript for "A &amp; B"'
    assert '<dc:title>Transcript for "A &amp; B"</dc:title>' in built["docProps/core.xml"].decode("utf8")
    assert "Ada One (00:00-00:02)" in document
    assert "Bo Two (00:03-00:04)" in document
    assert set(built) == set(template)
    changed = {n for n in template if built[n] != template[n]}
    assert changed == {"word/document.xml", "docProps/core.xml"}


def test_own_template_keeps_its_heading_and_other_parts(job, tmp_path):
    extra = {"word/styles.xml": "<styles/>", "word/header1.xml": "<hdr/>", "docProps/core.xml": "<dc:title>Old</dc:title>"}
    template = write_docx(tmp_path / "t.docx", [paragraph("Old heading", style="Heading1"), paragraph("Old body")], extra)
    docx.main([*job, "--template", str(template)])
    built = parts(job[2])
    document = built["word/document.xml"].decode("utf8")
    assert heading(document) == "Old heading"
    assert "Old body" not in document
    assert {n: d for n, d in built.items() if n != "word/document.xml"} == {n: d.encode("utf8") for n, d in extra.items()}


def test_the_template_may_be_the_file_it_replaces(job):
    extra = {"word/media/logo.bin": b"x" * (1 << 20)}
    write_docx(job[2], [paragraph("Old heading", style="Heading1"), paragraph("Old body")], extra)
    docx.main([*job, "--template", job[2]])
    built = parts(job[2])
    document = built["word/document.xml"].decode("utf8")
    assert heading(document) == "Old heading"
    assert "Good morning, everyone." in document
    assert built["word/media/logo.bin"] == extra["word/media/logo.bin"]
    assert not list(Path(job[2]).parent.glob("*.part"))


def test_a_template_without_a_heading_is_refused(job, tmp_path):
    template = write_docx(tmp_path / "t.docx", ["<w:tbl/>", paragraph("Old body")])
    with pytest.raises(SystemExit, match="must start with a heading paragraph"):
        docx.main([*job, "--template", str(template)])
    assert not Path(job[2]).exists()


def test_a_turn_no_pass_wrote_borrows_the_time_beside_it(job, capsys):
    Path(job[1]).write_text("# Cy Three\nYes?\n\n# Ada One\nGood morning, everyone.\n\n# Cy Three\nRight.\n\n"
                            "# Bo Two\nThank you.\n", encoding="utf8")
    docx.main([*job, "--title", "A"])
    document = parts(job[2])["word/document.xml"].decode("utf8")
    assert "Cy Three (00:00-00:00)" in document
    assert "Cy Three (00:02-00:02)" in document
    assert capsys.readouterr().out.count("the time is borrowed from the turn beside it") == 2


def test_the_wrong_work_folder_stops_the_build(job):
    Path(job[1]).write_text("# Ada One\nSomething else entirely.\n", encoding="utf8")
    with pytest.raises(SystemExit, match="is this the right work folder"):
        docx.main([*job, "--title", "A"])


def test_title_is_required_with_the_built_in_template(job):
    with pytest.raises(SystemExit, match="--title is required"):
        docx.main(job)
