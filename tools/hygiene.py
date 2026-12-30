#!/usr/bin/env python3
import ast
import io
import os
import re
import subprocess
import sys
import tokenize
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

MAX_BYTES = 12_000_000
GENERATED = {"lab/data.js"}
MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".mp4", ".webm", ".mov"}
BANNED = {"\u2014": "em dash", "\u2013": "en dash", "\u00b7": "middle dot",
          "&" + "mdash;": "em dash", "&" + "ndash;": "en dash", "&" + "middot;": "middle dot"}
PATHS = [
    r"(?<![\w.])/(?:Users|home|Volumes)/[^/\s\"'`<>()|\\.*\[]",
    r"(?<![\w.])(?:/private)?/(?:tmp|var/folders)/[\w.\-]",
    r"(?<![\w])[A-Za-z]:\\{1,2}Users\\",
]
KEYS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    r"\bgithub_pat_[A-Za-z0-9_]{30,}",
    r"\bsk-[A-Za-z0-9_\-]{20,}",
    r"\bhf_[A-Za-z0-9]{30,}",
    r"\bxox[abposr]-[A-Za-z0-9\-]{10,}",
    r"\bAIza[0-9A-Za-z_\-]{35}",
    r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}",
    r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password)\b[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_\-+/=]{16,}[\"']",
]
REGEX_AFTER = set("(,=:[!&|?{};+-*%<>~^}")
REGEX_WORDS = {"return", "typeof", "case", "throw", "delete", "void", "new", "in", "of", "do", "else", "yield", "await", "instanceof"}


def tracked(root):
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root, check=True, capture_output=True).stdout
    return sorted({p for p in out.decode("utf8").split("\0") if p and os.path.lexists(os.path.join(root, p))})


def line_of(text, i):
    return text.count("\n", 0, i) + 1


def blank(match):
    return re.sub(r"[^\n]", " ", match.group(0))


def without_code(markdown):
    text = re.sub(r"^ *(```|~~~).*?^ *\1[^\n]*$", blank, markdown, flags=re.S | re.M)
    return re.sub(r"(`+)(?:(?!\n\n).)+?\1", blank, text, flags=re.S)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        for key, value in attrs:
            if not value:
                continue
            if key in ("href", "src", "poster", "data-src"):
                self.found.append((line, value))
            elif key in ("srcset", "data-srcset"):
                self.found += [(line, part.split()[0]) for part in value.split(",") if part.strip()]


def links(name, text):
    found = []
    if name.endswith(".md"):
        text = without_code(text)
        for pattern in (r"\]\(\s*<([^>\n]*)>", r"\]\(\s*([^)\s<]+)", r"^ {0,3}\[[^\]^\n]+\]:\s*<?([^\s>]+)"):
            found += [(line_of(text, m.start(1)), m.group(1)) for m in re.finditer(pattern, text, flags=re.M)]
    parser = Links()
    parser.feed(text)
    return found + parser.found


def local_target(page, url):
    parts = urlsplit(url)
    if parts.scheme or parts.netloc or not parts.path:
        return None
    return os.path.normpath(os.path.join(os.path.dirname(page), unquote(parts.path))).replace(os.sep, "/")


def js_comments(text, css=False):
    i, n, last, word, braces = 0, len(text), "", "", []

    def template(k):
        while k < n:
            if text[k] == "\\":
                k += 2
            elif text[k] == "`":
                return k + 1, False
            elif text.startswith("${", k):
                return k + 2, True
            else:
                k += 1
        return n, False

    while i < n:
        c = text[i]
        if text.startswith("/*", i):
            yield i
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        elif not css and text.startswith("//", i):
            yield i
            end = text.find("\n", i)
            i = n if end < 0 else end
        elif c in "\"'":
            k = i + 1
            while k < n and text[k] not in (c, "\n"):
                k += 2 if text[k] == "\\" else 1
            i, last, word = k + 1, c, ""
        elif not css and (c == "`" or (c == "}" and braces and braces[-1] == 0)):
            if c == "}":
                braces.pop()
            i, opened = template(i + 1)
            if opened:
                braces.append(0)
            last, word = ("(" if opened else "`"), ""
        elif not css and c == "/" and (not last or last in REGEX_AFTER or word in REGEX_WORDS):
            k, inside = i + 1, False
            while k < n and text[k] != "\n" and (inside or text[k] != "/"):
                if text[k] == "\\":
                    k += 1
                elif text[k] in "[]":
                    inside = text[k] == "["
                k += 1
            i, last, word = k + 1, "a", ""
        else:
            if braces and c in "{}":
                braces[-1] += 1 if c == "{" else -1
            if c.isalnum() or c in "_$":
                word = word + c if i and (text[i - 1].isalnum() or text[i - 1] in "_$") else c
                last = c
            elif not c.isspace():
                last, word = c, ""
            i += 1


def hash_comments(text, shell):
    quote, block = "", None
    for number, line in enumerate(text.split("\n"), 1):
        indent = len(line) - len(line.lstrip(" "))
        if not shell and block is not None:
            if not line.strip():
                continue
            if indent > block:
                if line.lstrip().startswith("#"):
                    yield number
                continue
            block = None
        i = 0
        if not shell:
            quote = ""
        while i < len(line):
            c = line[i]
            if quote:
                if c == "\\" and quote == '"':
                    i += 1
                elif c == quote:
                    quote = ""
            elif shell and c == "\\":
                i += 1
            elif c in "\"'" and (shell or not line[:i].strip() or line[:i].rstrip()[-1] in ":-[{,="):
                quote = c
            elif c == "#" and (i == 0 or line[i - 1] in (" \t;&|(" if shell else " \t")):
                if not (number == 1 and line.startswith("#!")):
                    yield number
                break
            i += 1
        if not shell and not quote and re.search(r"(?:^|[:\-])\s+[|>][+\-0-9]*\s*(?:#.*)?$", line):
            block = indent


def python_comments(text):
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT and not (token.start[0] == 1 and token.string.startswith("#!")):
            yield token.start[0], "comment"
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                yield first.lineno, "docstring"


def comments(name, text):
    suffix = Path(name).suffix.lower()
    shell = suffix in (".sh", ".bash", ".zsh") or bool(re.match(r"#!.*\b(?:ba|z)?sh\b", text))
    if suffix == ".py":
        try:
            yield from python_comments(text)
        except (SyntaxError, tokenize.TokenError) as error:
            yield getattr(error, "lineno", None) or 1, "Python that does not parse"
    elif suffix in (".js", ".mjs", ".cjs", ".css"):
        for i in js_comments(text, css=suffix == ".css"):
            yield line_of(text, i), "comment"
    elif shell or suffix in (".yml", ".yaml", ".toml"):
        for number in hash_comments(text, shell):
            yield number, "comment"
    elif suffix in (".html", ".htm", ".md"):
        page = without_code(text) if suffix == ".md" else text
        for m in re.finditer(r"<(script|style)\b([^>]*)>(.*?)</\1\s*>", page, flags=re.S | re.I):
            if not re.search(r"json|text/plain", m.group(2)):
                for i in js_comments(m.group(3), css=m.group(1).lower() == "style"):
                    yield line_of(page, m.start(3) + i), "comment"
        rest = re.sub(r"(<(script|style)\b[^>]*>)(.*?)(</\2\s*>)",
                      lambda m: m.group(1) + re.sub(r"[^\n]", " ", m.group(3)) + m.group(4), page, flags=re.S | re.I)
        for m in re.finditer("<!" + "--", rest):
            yield line_of(rest, m.start()), "HTML comment"


def capital_headings(name, text):
    found = []
    if name.endswith(".md"):
        plain = re.sub(r"^ *(```|~~~).*?^ *\1[^\n]*$", blank, text, flags=re.S | re.M)
        found += [(m.start(), m.group(1)) for m in re.finditer(r"^#{1,6}[ \t]+(.+)$", plain, flags=re.M)]
    if name.endswith((".md", ".html")):
        found += [(m.start(), m.group(2)) for m in re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1>", text, flags=re.S | re.I)]
    for start, heading in found:
        letters = [c for c in re.sub(r"<[^>]+>|`[^`]*`", "", heading) if c.isalpha()]
        if len(letters) > 3 and all(c.isupper() for c in letters):
            yield line_of(text, start), "all-capitals heading"


def check_text(name, text):
    for number, line in enumerate(text.split("\n"), 1):
        if any(re.search(p, line) for p in PATHS):
            yield number, "machine path"
        if any(re.search(p, line) for p in KEYS):
            yield number, "looks like a key or token"
        if name not in GENERATED:
            for mark in sorted({what for sign, what in BANNED.items() if sign in line}):
                yield number, mark
    if name not in GENERATED:
        yield from capital_headings(name, text)
        yield from comments(name, text)


def check(root, names=None):
    root = Path(root)
    names = tracked(root) if names is None else names
    used, media = set(), []
    for name in names:
        path = root / name
        if path.is_symlink():
            yield name, 1, "symbolic link"
            continue
        if path.name.startswith("._"):
            yield name, 1, "macOS resource file"
            continue
        if path.stat().st_size > MAX_BYTES:
            yield name, 1, f"larger than {MAX_BYTES // 1_000_000} MB"
        if name.startswith("docs/") and path.suffix.lower() in MEDIA:
            media.append(name)
        data = path.read_bytes()
        if b"\0" in data:
            continue
        try:
            text = data.decode("utf8")
        except UnicodeDecodeError:
            continue
        for number, what in check_text(name, text):
            yield name, number, what
        if name.endswith((".md", ".html")):
            used |= {local_target(name, url) for _, url in links(name, text)}
        elif name.endswith(".css"):
            used |= {local_target(name, url) for url in re.findall(r"url\(\s*[\"']?([^\"')]+)", text)}
    for name in media:
        if name not in used:
            yield name, 1, "no page uses this picture or film"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    findings = list(check(root))
    for name, number, what in findings:
        print(f"{name}:{number}: {what}")
    print(f"hygiene: {len(findings)} findings" if findings else "hygiene: clean")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
