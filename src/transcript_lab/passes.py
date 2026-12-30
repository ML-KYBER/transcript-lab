import difflib
import glob
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import wave
import zipfile

import numpy as np

FILLERS = {"uh", "um", "uhm", "umm", "er", "erm", "ah", "eh", "ehm", "hmm", "hm", "mm", "mhm", "øh", "øhm", "æh", "æhm", "öh"}
CANON = {"alright": "all right", "ok": "okay", "favour": "favor", "realise": "realize", "realised": "realized",
         "unfavourable": "unfavorable", "toward": "towards", "procent": "percent", "pct": "percent", "kr": "kroner", "mio": "millioner"}
SHORT = {"mia": "milliarder", "osv": "og så videre", "pr": "per"}
NUMBERS = {w: k for k, w in enumerate(("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                       "fifteen sixteen seventeen eighteen nineteen").split())}
TENS = {w: 10 * k for k, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
ORDINALS = {w: k for k, w in enumerate(("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
                                        "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth").split(), 1)}
DANISH = {w: k for k, w in enumerate(("nul en to tre fire fem seks syv otte ni ti elleve tolv tretten fjorten femten seksten sytten "
                                      "atten nitten").split())} | {"et": 1}
DANISH_TENS = {w: 10 * k for k, w in enumerate("tyve tredive fyrre halvtreds tres halvfjerds firs halvfems".split(), 2)}
ALSO_ENGLISH = {"en", "et", "to", "fire"}
ORDER = ["co2", "pk3", "wv3", "qw3"]
WITHOUT_COHERE = ["wv3", "ed2", "pk3", "qw3"]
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


def in_digits(text):
    def ordinal(m):
        k = TENS.get(m[1], 0) + ORDINALS[m[2]]
        return f"{k}{'th' if 10 < k < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"

    def times(size):
        return lambda m: str((1 if m[1] == "a" else int(m[1])) * size + int(m[2] or 0))

    tens, units, single = "|".join(TENS), "|".join(list(NUMBERS)[1:10]), NUMBERS | TENS
    t = re.sub(rf"\b(?:({tens}) )?({'|'.join(ORDINALS)})\b", ordinal, text).replace("thirtieth", "30th")
    t = re.sub(rf"\b({tens}) ({units})\b", lambda m: str(TENS[m[1]] + NUMBERS[m[2]]), t)
    t = re.sub(rf"\b({'|'.join(single)})\b", lambda m: str(single[m[1]]), t)
    t = re.sub(r"\b(a|\d\d?) hundred(?:(?: and)? (\d\d?)\b(?! hundred))?", times(100), t)
    t = re.sub(r"\b(a|\d{1,3}) thousand(?:(?: and)? (\d{1,3})\b(?! thousand))?", times(1000), t)
    t = re.sub(r"\b(\d+) point (\d+(?: \d\b)*)", lambda m: f"{m[1]}.{m[2].replace(' ', '')}", t)
    return re.sub(r"\b(19|20) (\d\d)\b", r"\1\2", danish_in_digits(t))


def danish_in_digits(text):
    def times(size):
        return lambda m: str(int(DANISH.get(m[1], m[1] or 1)) * size + int(m[2] or 0))

    tens, alone = "|".join(DANISH_TENS), {w: k for w, k in (DANISH | DANISH_TENS).items() if w not in ALSO_ENGLISH}
    t = re.sub(rf"\b({'|'.join(DANISH)}) ?og ?({tens})\b", lambda m: str(DANISH[m[1]] + DANISH_TENS[m[2]]), text)
    t = re.sub(rf"\b({'|'.join(alone)})\b", lambda m: str(alone[m[1]]), t)
    t = re.sub(r"\b(?:(\d\d?|et|to|fire) )?hundrede\b(?: og (\d\d?)\b)?", times(100), t)
    t = re.sub(r"\b(?:(\d{1,3}|et|to|fire) )?tusinde?\b(?: og (\d{1,3})\b)?", times(1000), t)
    return re.sub(r"\b(\d+) komma (\d+(?: \d\b)*)", lambda m: f"{m[1]} {m[2].replace(' ', '')}", t)


def spoken(text):
    t = re.sub(r"\bq and a\b", "qanda", in_digits(text))
    t = re.sub(r"(?<=[^\W\d_]{2})is(e|ed|er|ers|es|ing|ations?)\b", r"iz\1", t)
    t = re.sub(rf"\b({'|'.join(SHORT)})\b", lambda m: SHORT[m[1]], t)
    t = re.sub(r"(?<=[^\W\d_]{2})-?(?=\d)", " ", t)
    t = re.sub(r"(?<![\w'])([b-hj-z])[ -](?=\d)", r"\1", t)
    return re.sub(r"\b([qh][1-4])[ -]?(\d\d)\b", r"\1 \2", t)


def plain(text):
    t = re.sub(r"\bwon't\b", "will not", text).replace("can't", "cannot").replace("shan't", "shall not").replace("let's", "let us")
    t = re.sub(r"\b(it|that|there|what|who|he|she|here|where)'s\b", r"\1 is", t.replace("n't", " not"))
    for short, full in (("'m", " am"), ("'re", " are"), ("'ve", " have"), ("'ll", " will")):
        t = t.replace(short, full)
    return spoken(t)


def load(path):
    with open(path, encoding="utf8") as f:
        words = json.load(f)["words"]
    return [{"n": n, "k": k, "raw": w["w"], "s": w["s"], "e": w["e"], "p": w["p"]} for k, w in enumerate(words) for n in norm(w["w"])]


def names(work):
    found = [os.path.basename(p)[5:-5] for p in glob.glob(os.path.join(work, "pass_*.json"))]
    if not found:
        sys.exit(f"no pass_*.json in {work}: run tlab asr first, or check the folder")
    order = ORDER if "co2" in found else WITHOUT_COHERE
    return [n for n in order if n in found] + sorted(n for n in found if n not in order)


def load_all(work):
    return {n: load(os.path.join(work, f"pass_{n}.json")) for n in names(work)}


def given_words(work):
    out = set()
    for n in names(work):
        with open(os.path.join(work, f"pass_{n}.json"), encoding="utf8") as f:
            out.update(norm(json.load(f).get("prompt") or ""))
    return out


def read_wav(work, name="audio16k.wav"):
    path = os.path.join(work, name)
    if not os.path.exists(path):
        sys.exit(f"no audio16k.wav in {work}: run tlab asr first, or check the folder")
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def ffmpeg(*args):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg was not found. On a Mac: brew install ffmpeg")
    if subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args]).returncode:
        sys.exit(f"ffmpeg could not read {args[args.index('-i') + 1]}")


def require_mlx():
    if any(importlib.util.find_spec(m) is None for m in ("mlx_audio", "mlx_whisper", "parakeet_mlx")):
        sys.exit("this step runs the models with MLX and needs an Apple Silicon Mac. To install them:\n"
                 "uv tool install 'transcript-lab[mlx] @ git+https://github.com/ML-KYBER/transcript-lab'")
    import mlx.core as mx
    mx.set_cache_limit(512 * 1024 * 1024)


def document_xml(path):
    with zipfile.ZipFile(path) as z:
        if "word/document.xml" not in z.namelist():
            sys.exit(f"{path} is not a Word file")
        return z.read("word/document.xml").decode("utf8")


def clock(text):
    t = 0.0
    for part in text.split(":"):
        t = t * 60 + float(part)
    return t


def platform_turns(docx_path):
    turns, label = [], r"(.+?)\s*\((\d{1,2}:\d\d(?::\d\d)?)\s*-\s*(\d{1,2}:\d\d(?::\d\d)?)\)"
    for p in re.findall(r"<w:p[ >].*?</w:p>", document_xml(docx_path), flags=re.S):
        text = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))).strip()
        if not text or re.search(r'<w:pStyle w:val="[^"]*(Heading|Overskrift|Title)', p):
            continue
        said = re.fullmatch(label, text) if "<w:b/>" in p else None
        if said:
            turns.append({"sp": said[1], "s": clock(said[2]), "e": clock(said[3]), "paras": []})
        else:
            if not turns:
                turns.append({"sp": "", "s": 0.0, "e": 0.0, "paras": []})
            turns[-1]["paras"].append(text)
    return turns


def platform_words(docx_path):
    said = [(w, t) for t, turn in enumerate(platform_turns(docx_path)) for para in turn["paras"] for w in para.split()]
    return [{"n": n, "k": k, "raw": w, "turn": t} for k, (w, t) in enumerate(said) for n in norm(w)]


def align(a, b):
    return difflib.SequenceMatcher(a=[w["n"] for w in a], b=[w["n"] for w in b], autojunk=False).get_opcodes()


def read_final(path):
    turns = []
    for n, line in enumerate(open(path, encoding="utf-8-sig").read().splitlines(), 1):
        if line.startswith("# "):
            turns.append({"sp": line[2:].strip(), "paras": [], "cur": []})
        elif line.startswith("#"):
            sys.exit(f"{path}, line {n}: a speaker line needs a space after the #")
        elif not line.strip():
            if turns and turns[-1]["cur"]:
                turns[-1]["paras"].append(" ".join(turns[-1]["cur"]))
                turns[-1]["cur"] = []
        elif turns:
            turns[-1]["cur"].append(line.strip())
        else:
            sys.exit(f"{path}, line {n}: text before the first speaker line, which looks like: # Name")
    if not turns:
        sys.exit(f"{path}: no speaker line, which looks like: # Name")
    for t in turns:
        if t["cur"]:
            t["paras"].append(" ".join(t["cur"]))
        del t["cur"]
    return turns


def final_of(work, final=None):
    path = final or os.path.join(work, "final.txt")
    if not os.path.exists(path):
        sys.exit(f"there is no {path}: finish the text with tlab edit, or save it under that name")
    return path


def ts(t, digits=1):
    t = round(t, digits)
    return f"{int(t // 60):02d}:{t % 60:0{digits + 3}.{digits}f}"


def window(spec):
    try:
        a, b = (clock(v) for v in spec.split("-"))
    except ValueError:
        sys.exit(f"'{spec}' is not a time span: write it as mm:ss-mm:ss")
    if b <= a:
        sys.exit(f"'{spec}' is not a time span: the end must come after the start")
    return a, b


def inside(span, seconds, who=""):
    if span[0] >= seconds or span[1] > seconds + 1:
        sys.exit(f"{who}{ts(span[0])}-{ts(span[1])} is outside the recording, which ends at {ts(seconds)}")
    return span[0], min(span[1], seconds)
