import argparse
import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from . import docx, page, srt, verify
from .passes import HERE, SR, align, norm, read_final, read_wav
from .places import bound, raw_span
from .timing import timed
from .worksheet import marks, paragraphs

ASSETS = os.path.join(HERE, "assets")
FILES = {"": ("edit.html", "text/html"), "edit.js": ("edit.js", "text/javascript"), "edit.css": ("edit.css", "text/css")}
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; media-src 'self'; "
                               "img-src data:; form-action 'none'; base-uri 'none'; frame-ancestors 'none'",
    "Cross-Origin-Resource-Policy": "same-origin", "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store"}
QUIET = 600


def tokens(words):
    return [{"n": n, "k": k} for k, w in enumerate(words) for n in norm(w)]


def moved(found, before, after):
    a, b = tokens(before), tokens(after)
    ops = align(a, b)
    for p in found:
        s = next((i for i, x in enumerate(a) if x["k"] >= p["i0"]), len(a))
        e = next((i for i, x in enumerate(a) if x["k"] >= p["i1"]), len(a))
        i0, i1 = raw_span(b, bound(ops, s, "s"), bound(ops, max(s, e), "e")) if b else (0, 0)
        beside = p["kind"] == "silence"
        yield dict(p, i0=i0, i1=i1, settled=before[p["i0"]:p["i1"] + beside] != after[i0:i1 + beside])


def by_pass(p, first):
    if "said" not in p:
        return []
    out = {p["draft"]: [first]}
    for n, text in p["said"].items():
        out.setdefault(text if n in p["differ"] else p["draft"], []).append(n)
    return [{"text": text, "by": by} for text, by in out.items()]


def aside(path):
    front, end = os.path.splitext(path)
    spare, n = f"{front}-before{end}", 1
    while os.path.exists(spare):
        n += 1
        spare = f"{front}-before{n}{end}"
    shutil.copyfile(path, spare)
    return os.path.basename(spare)


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def final_text(turns):
    blocks = [(t["sp"], [" ".join(p.split()) for p in t["paras"]]) for t in turns]
    return "\n".join(f"# {' '.join(sp.split()) or 'Speaker'}\n" + "\n\n".join(re.sub(r"^#", " #", p) for p in paras if p) + "\n"
                     for sp, paras in blocks if any(paras))


class Job:
    def __init__(self, work, final=None):
        self.work, self.final, self.lock = work, final or os.path.join(work, "final.txt"), threading.Lock()
        self.state = os.path.join(work, "edit.json")
        if os.path.exists(self.final):
            read_final(self.final)
        self.first, self.words, self.turns, self.found = marks(work)
        self.sign = hashlib.sha256(json.dumps([self.words, self.found], sort_keys=True).encode()).hexdigest()
        self.made = (self.saved() or {}).get("made", {})

    def saved(self):
        if not os.path.exists(self.state):
            return None
        with open(self.state, encoding="utf8") as f:
            return json.load(f)

    def text(self):
        if not os.path.exists(self.final):
            return None
        with open(self.final, encoding="utf-8-sig") as f:
            return f.read()

    def document(self):
        if self.text() is None:
            return self.words, [{"sp": t["sp"], "paras": paragraphs(self.words, t["i0"], t["i1"])} for t in self.turns], self.found
        told, words = timed(self.work, self.final)
        found = sorted(moved(self.found, [w["w"] for w in self.words], [w["w"] for w in words]), key=lambda p: (p["i0"], p["i1"]))
        turns, at = [], 0
        for t in told:
            sizes = np.cumsum([at] + [len(p.split()) for p in t["paras"]]).tolist()
            turns.append({"sp": t["sp"], "paras": list(zip(sizes, sizes[1:], strict=False))})
            at = sizes[-1]
        return words, turns, found

    def data(self):
        audio, saved = read_wav(self.work), self.saved()
        words, turns, found = self.document()
        step = max(1, len(audio) // 2400)
        peaks = np.abs(audio[:len(audio) // step * step].reshape(-1, step)).max(1)
        return {
            "title": saved["title"] if saved else page.title_of(self.work), "file": self.final, "duration": len(audio) / SR,
            "peaks": [round(float(x), 3) for x in peaks], "words": [[w["w"], w["s"], w["e"]] for w in words], "turns": turns,
            "marks": [{k: p[k] for k in ("id", "kind", "t", "e", "i0", "i1", "who", "settled") if k in p}
                      | {"options": by_pass(p, self.first)} for p in found],
            "state": saved["state"] if saved and saved["text"] == self.text() and saved["marks"] == self.sign else None}

    def save(self, sent):
        text = final_text(sent["turns"])
        with self.lock:
            saved, there = self.saved(), self.text()
            if there is not None and there not in ((saved or {}).get("text"), text):
                aside(self.final)
            state = {"title": sent["title"], "text": text, "marks": self.sign, "made": self.made, "state": sent["state"]}
            for path, content in ((self.final, text), (self.state, json.dumps(state, ensure_ascii=False))):
                with open(path + ".part", "w", encoding="utf8") as f:
                    f.write(content)
                os.replace(path + ".part", path)
        return {"saved": True}

    def check(self, sent):
        return verify.lists(self.work, self.final)

    def make(self, sent):
        name = re.sub(r'[/:\\\0<>"|?*]', " ", sent["title"]).strip(" .") or "transcript"
        path = os.path.join(self.work, name)
        files = {name + end: path + end for end in {"word": [".docx"], "page": [".html"], "subtitles": [".srt", ".vtt"]}[sent["what"]]}
        kept = [aside(p) for n, p in files.items() if os.path.exists(p) and digest(p) != self.made.get(n)]
        if sent["what"] == "word":
            docx.build(self.work, self.final, path + ".docx", sent["title"])
        elif sent["what"] == "page":
            page.build(self.work, self.final, path + ".html", sent["title"])
        else:
            srt.write(path, *srt.subtitles(self.work, self.final))
        self.made.update({n: digest(p) for n, p in files.items()})
        return {"files": [*files, *kept]}

    def show(self, sent):
        path = os.path.join(self.work, os.path.basename(sent["file"]))
        if sys.platform == "darwin" and os.path.exists(path):
            subprocess.run(["open", "-R", path])
        return {"shown": True}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def place(self):
        host, front = f"127.0.0.1:{self.server.server_port}", f"/{self.server.token}/"
        if self.headers.get("Host") != host or not self.path.startswith(front):
            return None
        return self.path[len(front):]

    def head(self, status, **more):
        self.send_response(status)
        for name, value in {**HEADERS, **{k.replace("_", "-"): v for k, v in more.items()}}.items():
            self.send_header(name, str(value))
        self.end_headers()

    def answer(self, body, kind, status=200):
        self.head(status, Content_Type=f"{kind}; charset=utf-8", Content_Length=len(body))
        self.wfile.write(body)

    def answer_json(self, data, status=200):
        self.answer(json.dumps(data, ensure_ascii=False).encode("utf8"), "application/json", status)

    def do_GET(self):
        name = self.place()
        try:
            if name in FILES:
                with open(os.path.join(ASSETS, FILES[name][0]), "rb") as f:
                    self.answer(f.read(), FILES[name][1])
            elif name == "data.json":
                self.answer_json(self.server.job.data())
            elif name == "sound.wav":
                self.sound(os.path.join(self.server.job.work, "audio16k.wav"))
            elif name == "open":
                self.stay()
            else:
                self.send_error(404)
        except ConnectionError:
            self.close_connection = True

    def sound(self, path):
        size = os.path.getsize(path)
        asked = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range") or "")
        start = int(asked[1]) if asked else 0
        end = min(int(asked[2]), size - 1) if asked and asked[2] else size - 1
        if start > end:
            self.send_error(416)
            return
        part = {"Content_Range": f"bytes {start}-{end}/{size}"} if asked else {}
        self.head(206 if asked else 200, Content_Type="audio/wav", Accept_Ranges="bytes", Content_Length=end - start + 1, **part)
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left:
                part = f.read(min(left, 1 << 16))
                self.wfile.write(part)
                left -= len(part)

    def stay(self):
        self.head(200, Content_Type="text/plain", Transfer_Encoding="chunked")
        with self.server.count:
            self.server.pages += 1
        try:
            while True:
                self.wfile.write(b"1\r\n\n\r\n")
                time.sleep(3)
        finally:
            with self.server.count:
                self.server.pages -= 1
                self.server.left = time.time()

    def do_POST(self):
        name, size = self.place(), int(self.headers.get("Content-Length") or 0)
        ours = self.headers.get("Origin") == f"http://127.0.0.1:{self.server.server_port}"
        if name not in ("save", "check", "make", "show") or not ours or self.headers.get("Content-Type") != "application/json":
            self.close_connection = True
            self.send_error(403)
            return
        try:
            self.answer_json(getattr(self.server.job, name)(json.loads(self.rfile.read(size))))
        except ConnectionError:
            self.close_connection = True
        except (SystemExit, OSError, ValueError, KeyError) as problem:
            self.answer_json({"problem": str(problem)}, 500)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def serve(job):
    server = Server(("127.0.0.1", 0), Handler)
    server.job, server.token = job, secrets.token_urlsafe(16)
    server.pages, server.left, server.count = 0, time.time(), threading.Lock()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/{server.token}/"


def show(job, note):
    server, url = serve(job)
    print(f"The page opens in your browser. If it does not, open this address:\n{url}\n\n{note}")
    webbrowser.open(url)
    try:
        while server.pages or time.time() - server.left < QUIET:
            time.sleep(1)
    except KeyboardInterrupt:
        print()
    server.shutdown()


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Finish the transcript on a page in your browser: hear every doubtful place, "
                                 "choose the wording, name the speakers, make the files. The page comes from this Mac and is only "
                                 "reachable on it. Everything is saved in WORK/final.txt as you go.")
    ap.add_argument("work")
    ap.add_argument("final", nargs="?", help="the text to work on, default WORK/final.txt, made from the draft if it is not there")
    a = ap.parse_args(argv)
    job = Job(a.work, a.final)
    show(job, f"Everything is saved in {job.final} as you go. To stop, close the page and press Ctrl-C here.\n"
              f"To go on later: tlab edit {shlex.join([a.work, *([a.final] if a.final else [])])}")


if __name__ == "__main__":
    main()
