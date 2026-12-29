import argparse
import html
import re
import zipfile

from .passes import document_xml


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Print the text of a transcript .docx: header, headings, "
                                 "bold speaker labels and paragraphs.")
    ap.add_argument("files", nargs="+", help="one or more .docx files")
    a = ap.parse_args(argv)
    for path in a.files:
        x = document_xml(path)
        z = zipfile.ZipFile(path)
        for part in sorted(n for n in z.namelist() if re.match(r"word/header\d*\.xml", n)):
            text = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", z.read(part).decode("utf8"))))
            if text.strip():
                print(f"[header] {text.strip()}")
        n = 0
        for p in re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S):
            text = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))).strip()
            if not text:
                continue
            n += 1
            style = re.search(r'<w:pStyle w:val="([^"]+)"', p)
            tag = f"[{style.group(1)}] " if style else ("** " if "<w:b/>" in p else "")
            print(f"{tag}{text}")
        print(f"({n} paragraphs with text)")


if __name__ == "__main__":
    main()
