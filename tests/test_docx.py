import re
import zipfile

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
    work = make_work(pk2="good morning everyone thank you")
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


def test_title_is_required_with_the_built_in_template(job):
    with pytest.raises(SystemExit, match="--title is required"):
        docx.main(job)
