import json
import os
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)
OUT = os.path.join(DEMO, "call", "platform-transcript.docx")
STAMP = (2026, 1, 1, 0, 0, 0)
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
PKG = "http://schemas.openxmlformats.org/package/2006"
DOC = "http://schemas.openxmlformats.org/officeDocument/2006"
MAIN = "application/vnd.openxmlformats-officedocument.wordprocessingml"
TITLE = 'Transcript for "Lumavik Q3 2026"'
DISCLAIMER = "This transcript was produced automatically and may contain errors."

TURNS = [
    ("Ingrid Dall", "Good morning, everyone", "Marcus, please go ahead.", [
        "Good morning everyone, and welcome to Lumovic's presentation of the third quarter of 2026. My name is Ingrid Dall, "
        "and I am Head of Investor Relations. With me today are our CEO, Marcus Lindquist, and our CFO, Helena Brandt.",
        "Marcus will start with the highlights, Helena will go through the numbers, and after that we will open the line "
        "for Q&A. Marcus, please go ahead.",
    ]),
    ("Marcus Lindquist", "Thank you, Ingrid, and good morning.", "for the first time.", [
        "Thank you, Ingrid, and good morning. The third quarter was a strong one for Lumovic. Revenue grew 14% to 412 million "
        "euros, and we saw growth in both Systems and Service. We are very pleased with this performance, which reflects "
        "the hard work of the whole team.",
        "Demand for large heat pumps for district heating continues to be strong, particularly in Germany and Poland. "
        "Order intake was 468 million euros, which gives a book-to-bill of 1.14, and the order backlog passed 1.42 billion "
        "euros for the first time.",
    ]),
    ("Helena Brandt", "In July we closed", "Helena.", [
        "In July we closed the acquisition of Castrana, the control software company in Gdansk. The integration is on plan, "
        "and the first Lumovic units with Castrana controls will ship in Q1 2027. We have also decided to expand the plant "
        "in Alborg. The new line adds capacity for about 40 large units a year and will be ready by the summer of 2027.",
        "On that basis, we are raising our revenue guidance for the full year, and Helena will come back to that.",
    ]),
    ("Marcus Lindquist", "Thank you, Marcus.", "And with that, back to you, Ingrid.", [
        "Thank you, Marcus. Let me start with revenue. Systems revenue was 287 million euros, up from 246 million last year, "
        "and Service",
        "revenue was 125 million, up from 115 million. Total revenue was therefore 412 million euros, compared with "
        "361 million in the third quarter of 2025.",
        "EBITDA came in at 61.8 million euros, a margin of 14%, which is 180 basis points above last year. The improvement "
        "is driven by better pricing in Systems and a higher share of service contracts. Free cash flow was 38 million euros, "
        "and net debt ended at 1.3 times EBITDA, which includes the payment for Castrana.",
        "Turning to the outlook, we now expect revenue for the full year of 1.58 to 1.62 billion euros, up from 1.55 to "
        "1.60 billion. The margin range of 14 to 15% stays where it was, so the margin guidance is changed. And with that, "
        "back to you, Ingrid.",
    ]),
    ("Ingrid Dall", "Thank you, Helena.", "Tom, please go ahead.", [
        "Thank you, Helena. We will now take questions. The first question comes from Tom Okefer at Harbor Street Research. "
        "Tom, please go ahead.",
    ]),
    ("Tom Okefer", "Yes, hi, good morning", "Can you confirm that?", [
        "Yes, hi, good morning, and thanks for taking my questions. I have two questions, please. First, on the backlog. "
        "You mentioned 1.24 billion. How much of that is for delivery in 2027? And second, there was a report about a large "
        "order in the United States, worth USD 30 million. Can you confirm that?",
    ]),
    ("Marcus Lindquist", "Thanks, Tom.", "Helena, will you take that?", [
        "Thanks, Tom. On the backlog, a bit more than half is for delivery next year, so around 650 million euros. "
        "The rest runs into 2028 and 2029, mostly the large German projects. On the American order, yes, we can confirm it. "
        "It is a district energy project in Minnesota. Helena, will you take that?",
    ]),
    ("Helena Brandt", "Sure.", "over the life of the contract.", [
        "Sure. The contract value is about $32 million, and we expect to book it in the fourth quarter. Is that at group "
        "margin? Slightly below in the first year because of the startup costs, but in line with the group over the life "
        "of the contract.",
    ]),
    ("Tom Okefer", "Understood.", "inside the capex guidance?", [
        "Understood. And one more, if I may. The expansion in Alborg, what is the investment, and is it inside the capex "
        "guidance?",
    ]),
    ("Helena Brandt", "The investment is 45 million euros", "4% of revenue.", [
        "The investment is 45 million euros over two years, about 15 million of it this year, and yes, it is inside the "
        "guidance of 4% of revenue.",
    ]),
    ("Tom Okefer", "Perfect.", "Thank you.", [
        "Perfect. Thank you.",
    ]),
    ("Ingrid Dall", "Thank you, Tom.", "Sara, please go ahead.", [
        "Thank you, Tom. The next question comes from Sarah Whitfield at Calder Fintch. Sarah, please go ahead.",
    ]),
    ("Sarah Whitfield", "Good morning.", "once the integration is done?", [
        "Good morning, thank you. I have a question on Castrana. What did it contribute to revenue in the quarter, and what "
        "should we expect for the margin once the integration is done?",
    ]),
    ("Helena Brandt", "Kestrana contributed 9 million euros", "second half of 2027.", [
        "Castrana contributed 9 million euros in the quarter, so organic growth was a little under 20%. On margin, software "
        "has a higher margin than our hardware, so over time it helps, but in 2026 the integration costs take that away. "
        "We do not expect a net effect on the margin before the second half of 2027.",
    ]),
    ("Sarah Whitfield", "That's clear.", "that were discussed?", [
        "That is clear. And a follow-up on Poland, if I may. You said demand is high there. Is there any risk from the "
        "subsidy changes that were discussed?",
    ]),
    ("Helena Brandt", "We follow that closely.", "So, no, we are not concerned.", [
        "We follow that closely. The scheme for district heating was confirmed in September, and it runs until the end of "
        "2029, so we do see a risk for the projects in our backlog. For new orders, the customers tell us they will go ahead "
        "with or without the top-up. So, no, we are not concerned.",
    ]),
    ("Sarah Whitfield", "Great.", "Thank you very much.", [
        "Great, thank you very much.",
    ]),
    ("Ingrid Dall", "Thank you, Sara.", "Thank you for joining, and have a good day.", [
        "Thank you, Sarah. There are no more questions on the line, so that concludes today's call. The presentation and "
        "the report are available on our website, and the next report, for the fourth quarter, is due on 9 February 2027. "
        "Thank you for joining, and have a good day.",
    ]),
]

ERRORS = [
    {"kind": "speaker", "what": "one speaker split in two", "platform": "Helena Brandt, from 'In July we closed'",
     "truth": "Marcus Lindqvist is still speaking"},
    {"kind": "speaker", "what": "speakers swapped", "platform": "Marcus Lindquist gives the financial review",
     "truth": "Helena Brandt gives it"},
    {"kind": "speaker", "what": "speakers swapped", "platform": "Helena Brandt answers the question on Poland",
     "truth": "Marcus Lindqvist answers it"},
    {"kind": "speaker", "what": "interjection missed", "platform": "(nothing)", "truth": "Tom Okafor: Okay."},
    {"kind": "speaker", "what": "interjection missed", "platform": "(nothing)", "truth": "Sara Whitfield: Right."},
    {"kind": "speaker", "what": "question merged into the answer", "platform": "Helena Brandt: Is that at group margin?",
     "truth": "Tom Okafor: And is that at group margin?"},
    {"kind": "invented", "what": "a sentence nobody said",
     "platform": "We are very pleased with this performance, which reflects the hard work of the whole team.", "truth": "(nothing)"},
    {"kind": "number", "what": "wrong number", "platform": "the order backlog passed 1.42 billion euros",
     "truth": "the order backlog passed 1.24 billion euros"},
    {"kind": "number", "what": "the slip kept, the correction dropped", "platform": "a margin of 14%", "truth": "a margin of 15%"},
    {"kind": "number", "what": "wrong number", "platform": "organic growth was a little under 20%",
     "truth": "organic growth was a little under 12%"},
    {"kind": "meaning", "what": "opposite meaning, the syllable the noise gate cut", "platform": "the margin guidance is changed",
     "truth": "the margin guidance is unchanged"},
    {"kind": "meaning", "what": "opposite meaning, a dropped word", "platform": "so we do see a risk for the projects in our backlog",
     "truth": "so we do not see a risk for the projects in our backlog"},
    {"kind": "paragraph", "what": "paragraph broken in the middle of a sentence",
     "platform": "... and Service / revenue was 125 million ...",
     "truth": "one sentence"},
    {"kind": "rewrite", "what": "reworded",
     "platform": "Demand for large heat pumps for district heating continues to be strong, particularly in",
     "truth": "Demand for large heat pumps in district heating remains high, especially in"},
    {"kind": "rewrite", "what": "reworded", "platform": "The improvement is driven by better pricing in Systems and a higher share",
     "truth": "The improvement comes from better pricing in Systems and from a higher share"},
    {"kind": "rewrite", "what": "reworded", "platform": "Total revenue was therefore 412 million euros",
     "truth": "So total revenue was 412 million euros"},
    {"kind": "name", "what": "names as the recogniser heard them",
     "platform": "Lumovic, Castrana, Lindquist, Dall, Okefer, Harbor Street Research, Sarah, Calder Fintch, Alborg",
     "truth": "Lumavik, Kestrana, Lindqvist, Dahl, Okafor, Harbour Street Research, Sara, Calder Finch, Aalborg"},
    {"kind": "notation", "what": "notation changed", "platform": "Q1 2027; 9 February 2027", "truth": "Q1 '27; the 9th of February 2027"},
]


def mmss(x):
    x = int(x)
    return f"{x // 60:02d}:{x % 60:02d}"


def spans():
    lines = json.load(open(os.path.join(DEMO, "key", "timeline.json"), encoding="utf8"))["lines"]
    out, at = [], 0
    for label, first, last, paras in TURNS:
        i = next(k for k in range(at, len(lines)) if lines[k]["spoken"].startswith(first))
        j = next(k for k in range(i, len(lines)) if lines[k]["spoken"].endswith(last))
        out.append((label, lines[i]["start"], lines[j]["end"], paras))
        at = j + 1
    return out


def paragraph(text, bold=False, style=None):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    rpr = "<w:rPr><w:b/><w:bCs/></w:rPr>" if bold else ""
    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def parts():
    body = [paragraph(TITLE, style="Heading1"), "<w:p/>"]
    for label, start, end, paras in spans():
        body.append(paragraph(f"{label} ({mmss(start)}-{mmss(end)})", bold=True))
        for p in paras:
            body.append(paragraph(p))
            body.append("<w:p/>")
    body.pop()
    sect = ('<w:sectPr><w:headerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1418" w:right="1304" w:bottom="1418" w:left="1304" w:header="709" w:footer="709" w:gutter="0"/></w:sectPr>')
    return {
        "[Content_Types].xml": (
            f'<Types xmlns="{PKG}/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/word/document.xml" ContentType="{MAIN}.document.main+xml"/>'
            f'<Override PartName="/word/styles.xml" ContentType="{MAIN}.styles+xml"/>'
            f'<Override PartName="/word/header1.xml" ContentType="{MAIN}.header+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            "</Types>"),
        "_rels/.rels": (
            f'<Relationships xmlns="{PKG}/relationships">'
            f'<Relationship Id="rId1" Type="{DOC}/relationships/officeDocument" Target="word/document.xml"/>'
            f'<Relationship Id="rId2" Type="{PKG}/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            "</Relationships>"),
        "docProps/core.xml": (
            f'<cp:coreProperties xmlns:cp="{PKG}/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            "<dc:title>Lumavik Q3 2026, platform transcript (demo)</dc:title><dc:creator></dc:creator>"
            "<cp:lastModifiedBy></cp:lastModifiedBy>"
            '<dcterms:created xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:created>'
            '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:modified>'
            "</cp:coreProperties>"),
        "word/_rels/document.xml.rels": (
            f'<Relationships xmlns="{PKG}/relationships">'
            f'<Relationship Id="rId1" Type="{DOC}/relationships/styles" Target="styles.xml"/>'
            f'<Relationship Id="rId3" Type="{DOC}/relationships/header" Target="header1.xml"/>'
            "</Relationships>"),
        "word/styles.xml": (
            f"<w:styles {W}><w:docDefaults>"
            '<w:rPrDefault><w:rPr><w:rFonts w:ascii="Verdana" w:hAnsi="Verdana" w:cs="Verdana"/><w:sz w:val="20"/>'
            '<w:szCs w:val="20"/><w:lang w:val="en-GB"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="288" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>'
            '<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="160"/><w:outlineLvl w:val="0"/></w:pPr>'
            '<w:rPr><w:b/><w:bCs/><w:sz w:val="30"/><w:szCs w:val="30"/></w:rPr></w:style>'
            '<w:style w:type="paragraph" w:styleId="Header"><w:name w:val="header"/><w:basedOn w:val="Normal"/>'
            '<w:rPr><w:color w:val="767676"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr></w:style>'
            "</w:styles>"),
        "word/header1.xml": f'<w:hdr {W}>{paragraph(DISCLAIMER, style="Header")}</w:hdr>',
        "word/document.xml": f'<w:document {W} {R}><w:body>{"".join(body)}{sect}</w:body></w:document>',
    }


def main():
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name, xml in parts().items():
            info = zipfile.ZipInfo(name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, (HEAD + xml).encode("utf8"))
    json.dump(ERRORS, open(os.path.join(DEMO, "key", "platform-errors.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    words = sum(len(p.split()) for t in TURNS for p in t[3])
    print(f"{len(TURNS)} turns, {words} words, {len(ERRORS)} planted errors -> {OUT}")


if __name__ == "__main__":
    main()
