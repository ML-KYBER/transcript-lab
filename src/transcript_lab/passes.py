import difflib
import glob
import html
import importlib.util
import json
import os
import re
import sys
import wave
import zipfile

import numpy as np

FILLERS = {"uh", "um", "uhm", "umm", "er", "erm", "ah", "eh", "ehm", "hmm", "hm", "mm", "mhm", "øh", "øhm", "æh", "æhm", "öh"}
CANON = {"alright": "all right", "ok": "okay", "favour": "favor", "realise": "realize", "realised": "realized",
         "unfavourable": "unfavorable", "toward": "towards"}
ORDER = ["pk2", "pk3", "wv3", "wtu"]
SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "assets", "template.docx")


def norm(text):
    t = text.lower().replace("\u2019", "'").replace("\u2014", " ").replace("\u2013", " ")
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)
    t = t.replace("%", " percent ").replace("$", " ").replace("per cent", "percent")
    t = re.sub(r"\bq\s*(&|<unk>|and)?\s*a\b", " qanda ", t)
    t = t.replace("<unk>", " ")
    t = re.sub(r"(?<=[^\W\d_])-(?=[^\W\d_])", " ", t)
    t = re.sub(r"[^\w\s'.\-]", " ", t)
    out = []
    for w in t.split():
        w = w.strip(".-'")
        if w and w not in FILLERS:
            out.extend(CANON.get(w, w).split())
    return out


def load(path):
    d = json.load(open(path, encoding="utf8"))
    out = []
    for w in d["words"]:
        for n in norm(w["w"]):
            out.append({"n": n, "raw": w["w"], "s": w["s"], "e": w["e"], "p": w["p"]})
    return out


def names(work):
    found = [os.path.basename(p)[5:-5] for p in glob.glob(os.path.join(work, "pass_*.json"))]
    return [n for n in ORDER if n in found] + sorted(n for n in found if n not in ORDER)


def load_all(work):
    return {n: load(os.path.join(work, f"pass_{n}.json")) for n in names(work)}


def read_wav(work):
    with wave.open(os.path.join(work, "audio16k.wav")) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def require_mlx():
    if any(importlib.util.find_spec(m) is None for m in ("mlx_whisper", "parakeet_mlx")):
        sys.exit("this step runs the models with MLX and needs an Apple Silicon Mac: pip install 'transcript-lab[mlx]'")


def platform_words(docx_path):
    x = zipfile.ZipFile(docx_path).read("word/document.xml").decode("utf8")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S):
        text = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))).strip()
        if not text or re.search(r'<w:pStyle w:val="[^"]*(Heading|Overskrift|Title)', p):
            continue
        if "<w:b/>" in p and re.match(r"^.+\(\d\d:\d\d(:\d\d)?\s*-\s*\d\d:\d\d(:\d\d)?\)$", text):
            continue
        out += [{"n": n, "raw": n} for n in norm(text)]
    return out


def align(a, b):
    return difflib.SequenceMatcher(a=[w["n"] for w in a], b=[w["n"] for w in b], autojunk=False).get_opcodes()


def read_final(path):
    turns = []
    for line in open(path, encoding="utf8").read().splitlines():
        if line.startswith("# "):
            turns.append({"sp": line[2:].strip(), "paras": [], "cur": []})
        elif not line.strip():
            if turns and turns[-1]["cur"]:
                turns[-1]["paras"].append(" ".join(turns[-1]["cur"]))
                turns[-1]["cur"] = []
        elif turns:
            turns[-1]["cur"].append(line.strip())
    for t in turns:
        if t["cur"]:
            t["paras"].append(" ".join(t["cur"]))
        del t["cur"]
    return turns


def ts(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def window(spec):
    def sec(v):
        parts = [float(x) for x in v.split(":")]
        return parts[0] * 60 + parts[1] if len(parts) == 2 else parts[0]
    a, b = spec.split("-")
    return sec(a), sec(b)
