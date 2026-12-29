import argparse
import difflib
import math
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

from .passes import TEMPLATE, document_xml, load_all, norm, read_final


def mmss(x):
    x = math.floor(x)
    return f"{x // 3600}:{x // 60 % 60:02d}:{x % 60:02d}" if x >= 3600 else f"{x // 60:02d}:{x % 60:02d}"


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Build the Word file from a final transcript. The turn "
                                 "timestamps come from the passes.")
    ap.add_argument("work")
    ap.add_argument("final")
    ap.add_argument("out")
    ap.add_argument("--template", default=None,
                    help="a transcript .docx whose heading, header and styles are kept; default the built-in template")
    ap.add_argument("--title", default=None, help='heading becomes: Transcript for "TITLE"')
    a = ap.parse_args(argv)
    template = a.template or TEMPLATE
    if not a.template and not a.title:
        sys.exit("--title is required with the built-in template")
    turns = read_final(a.final)
    fin, owner = [], []
    for k, t in enumerate(turns):
        for p in t["paras"]:
            for n in norm(p):
                fin.append(n)
                owner.append(k)
    tmap = {}
    for h in load_all(a.work).values():
        sm = difflib.SequenceMatcher(a=fin, b=[w["n"] for w in h], autojunk=False)
        for i, j, size in sm.get_matching_blocks():
            for d in range(size):
                tmap.setdefault(i + d, h[j + d])
    for k, t in enumerate(turns):
        idx = [i for i, o in enumerate(owner) if o == k and i in tmap]
        t["s"], t["e"] = (tmap[idx[0]]["s"], tmap[idx[-1]]["e"]) if idx else (None, None)
        t["cov"] = len(idx) / max(1, owner.count(k))
    if all(t["s"] is None for t in turns):
        sys.exit("no turn matches any pass: is this the right work folder?")
    for k, t in enumerate(turns):
        if t["s"] is None:
            before = [u["e"] for u in turns[:k] if u["e"] is not None]
            t["s"] = t["e"] = before[-1] if before else next(u["s"] for u in turns[k:] if u["s"] is not None)
    doc = document_xml(template)
    with zipfile.ZipFile(template) as zin:
        parts_in = [(item, zin.read(item.filename)) for item in zin.infolist() if not item.filename.endswith("/")]
    body = doc.index("<w:body>") + len("<w:body>")
    if not re.match(r"\s*<w:p[ >]", doc[body:]):
        sys.exit(f"{template} must start with a heading paragraph")
    head_end = doc.index("</w:p>", body) + len("</w:p>")
    head = doc[body:head_end]
    if a.title:
        texts = re.findall(r"(<w:t[^>]*>)([^<]*)(</w:t>)", head)
        new = escape(f'Transcript for "{a.title}"')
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
    unfinished = a.out + ".part"
    with zipfile.ZipFile(unfinished, "w", zipfile.ZIP_DEFLATED) as zout:
        for item, data in parts_in:
            if item.filename == "word/document.xml":
                data = "".join(parts).encode("utf8")
            elif item.filename == "docProps/core.xml" and a.title:
                data = re.sub(r"<dc:title>[^<]*</dc:title>|<dc:title/>", lambda m: f"<dc:title>{new}</dc:title>",
                              data.decode("utf8")).encode("utf8")
            zout.writestr(item, data)
    os.replace(unfinished, a.out)
    for t in turns:
        flag = "" if t["cov"] > 0.8 else "   <- few words matched, check this time"
        if not t["cov"]:
            flag = "   <- no words matched, the time is borrowed from the turn beside it"
        print(f"{t['sp'][:20]:20s} {mmss(t['s'])}-{mmss(t['e'])}  {len(t['paras'])} para  {t['cov']:.0%}{flag}")
    print(f"{len(turns)} turns, {sum(len(p.split()) for t in turns for p in t['paras'])} words -> {a.out}")


if __name__ == "__main__":
    main()
