import html
import re
import sys
import zipfile
from collections import Counter

from .places import SMALL

MOST = 120
PARTS = r"(word/document|ppt/slides/slide\d+)\.xml"
DATES = set("January February March April May June July August September October November December "
            "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split())
LINKS = {"of", "and", "&", "de", "van", "von", "der", "den", "af", "og", "la", "le", "du", "di"}


def text_of(path):
    if path.lower().endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if path.lower().endswith((".docx", ".pptx")):
        with zipfile.ZipFile(path) as z:
            pages = [z.read(n).decode("utf8") for n in z.namelist() if re.fullmatch(PARTS, n)]
        return "\n".join(html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</[aw]:p>", "\n", page))) for page in pages)
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except UnicodeDecodeError:
        sys.exit(f"{path}: --material reads .pdf, .docx, .pptx and plain text")


def names_in(text):
    text = re.sub(r"-\n(?=[a-z])", "", text)
    small = Counter(re.findall(r"(?<![\w.])[^\W\d_A-Z][\w'’]*", text))
    found = Counter()
    for line in re.split(r"[\n\t|•,;()\[\]/\"“”]|(?<=[.:?!])\s", text):
        run = []
        for word in [*re.findall(r"[\w&][\w&'’.\-]*", line), ""]:
            bare = word.strip(".'’-").removesuffix("'s").removesuffix("’s")
            if bare[:1].isupper() and bare not in DATES and bare.lower() not in SMALL and not small[bare.lower()]:
                run.append(bare)
                if bare == word:
                    continue
            elif run and word in LINKS:
                run.append(word)
                continue
            while run and run[-1] in LINKS:
                run.pop()
            if run and len("".join(run)) > 1:
                found[" ".join(run)] += 1
            run = []
    return found


def names(paths):
    found = sum((names_in(text_of(p)) for p in paths), Counter())
    return [name for name, _ in found.most_common(MOST)]
