import argparse
import math
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

from .passes import TEMPLATE, document_xml, final_of
from .timing import timed


def mmss(x):
    x = math.floor(x)
    return f"{x // 3600}:{x // 60 % 60:02d}:{x % 60:02d}" if x >= 3600 else f"{x // 60:02d}:{x % 60:02d}"


def turn_times(work, final):
    turns, words = timed(work, final)
    for k, t in enumerate(turns):
        own = [w for w in words if w["turn"] == k]
        heard = [w for w in own if w["heard"]]
        t["s"], t["e"] = (heard[0]["s"], heard[-1]["e"]) if heard else (None, None)
        t["cov"] = len(heard) / max(1, len(own))
    if all(t["s"] is None for t in turns):
        sys.exit("no turn matches any pass: is this the right work folder?")
    for k, t in enumerate(turns):
        if t["s"] is None:
            before = [u["e"] for u in turns[:k] if u["e"] is not None]
            t["s"] = t["e"] = before[-1] if before else next(u["s"] for u in turns[k:] if u["s"] is not None)
    return turns


def build(work, final, out, title=None, template=None):
    template = template or TEMPLATE
    turns, doc = turn_times(work, final), document_xml(template)
    with zipfile.ZipFile(template) as zin:
        parts_in = [(item, zin.read(item.filename)) for item in zin.infolist() if not item.filename.endswith("/")]
    body = doc.index("<w:body>") + len("<w:body>")
    if not re.match(r"\s*<w:p[ >]", doc[body:]):
        sys.exit(f"{template} must start with a heading paragraph")
    head_end = doc.index("</w:p>", body) + len("</w:p>")
    head = doc[body:head_end]
    if title:
        texts = re.findall(r"(<w:t[^>]*>)([^<]*)(</w:t>)", head)
        new = escape(f'Transcript for "{title}"')
        for n, (o, old, c) in enumerate(texts):
            head = head.replace(o + old + c, o + (new if n == 0 else "") + c, 1)
    sect = doc[doc.rindex("<w:sectPr"):]
    empty = "<w:p/>"
    parts = [doc[:body], head, empty]
    for t in turns:
        parts.append(f'<w:p><w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space="preserve">'
                     f'{escape(t["sp"])} ({mmss(t["s"])}-{mmss(t["e"])})</w:t></w:r></w:p>')
        for p in t["paras"]:
            parts.append(f'<w:p><w:r><w:t xml:space="preserve">{escape(p)}</w:t></w:r></w:p>')
            parts.append(empty)
    parts.pop()
    parts.append(sect)
    unfinished = out + ".part"
    with zipfile.ZipFile(unfinished, "w", zipfile.ZIP_DEFLATED) as zout:
        for item, data in parts_in:
            if item.filename == "word/document.xml":
                data = "".join(parts).encode("utf8")
            elif item.filename == "docProps/core.xml" and title:
                data = re.sub(r"<dc:title>[^<]*</dc:title>|<dc:title/>", lambda m: f"<dc:title>{new}</dc:title>",
                              data.decode("utf8")).encode("utf8")
            zout.writestr(item, data)
    os.replace(unfinished, out)
    return turns


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Build the Word file from a final transcript. The turn "
                                 "timestamps come from the passes.")
    ap.add_argument("work")
    ap.add_argument("final", nargs="?", help="default WORK/final.txt")
    ap.add_argument("out", nargs="?", help="default the name of the final text, as .docx")
    ap.add_argument("--template", default=None,
                    help="a transcript .docx whose heading, header and styles are kept; default the built-in template")
    ap.add_argument("--title", default=None, help='heading becomes: Transcript for "TITLE"')
    a = ap.parse_args(argv)
    if not a.template and not a.title:
        sys.exit("--title is required with the built-in template")
    final = final_of(a.work, a.final)
    out = a.out or os.path.splitext(final)[0] + ".docx"
    turns = build(a.work, final, out, a.title, a.template)
    for t in turns:
        flag = "" if t["cov"] > 0.8 else f"   <- the models heard only {t['cov']:.0%} of its words, check this time"
        if not t["cov"]:
            flag = "   <- the models heard none of its words, the time is borrowed from the turn beside it"
        print(f"{t['sp'][:20]:20s} {mmss(t['s'])}-{mmss(t['e'])}  {len(t['paras'])} para{flag}")
    print(f"{len(turns)} turns, {sum(len(p.split()) for t in turns for p in t['paras'])} words -> {out}")


if __name__ == "__main__":
    main()
