import json
import re
from itertools import pairwise
from pathlib import Path

from transformers.models.whisper.english_normalizer import EnglishTextNormalizer

from transcript_lab.passes import FILLERS, in_digits, norm

HERE = Path(__file__).resolve().parent
ENGLISH = EnglishTextNormalizer({})
ORDINALS = {w: f"{k}{'st' if k == 1 else 'nd' if k == 2 else 'rd' if k == 3 else 'th'}" for k, w in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth".split(), 1)}
SPELLED = re.compile(r"(?<![\w'.])(?:[A-Z](?:[ .]+[A-Z](?![\w']))+|[a-z](?:[ .]+[a-z](?![\w']))+)")
PERIOD = re.compile(r"\b([QqHh])\s?(?:([1-4])|(one|two|three|four))\b")


def joined(m):
    letters = re.sub(r"[ .]", "", m.group())
    return m.group() if set(letters.lower()) <= {"a", "i"} else letters


def period(m):
    k = int(m[2]) - 1 if m[2] else ("one", "two", "three", "four").index(m[3])
    return f"{m[1].lower()}period{'abcd'[k]}"


def tokens(text, lang="en"):
    if lang == "da":
        return in_digits(" ".join(norm(re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", text)))).split()
    text = re.sub(r"\b[Qq]\s*(?:&|and)\s*[Aa]\b", "qanda", PERIOD.sub(period, text.replace("\u2019", "'")))
    text = re.sub(rf"\b({'|'.join(ORDINALS)})\b", lambda m: ORDINALS[m[0].lower()], SPELLED.sub(joined, text), flags=re.I)
    words = ENGLISH(text).replace("alright", "all right").replace("okay", "ok").split()
    return [w for w in words if re.search(r"\w", w) and w not in FILLERS]


def calls():
    listed = json.loads((HERE / "calls.json").read_text(encoding="utf8"))
    return [HERE / "work" / c["call"] for c in listed if (HERE / "work" / c["call"] / "said.json").exists()]


def corrected():
    return sorted(p.parent for p in (HERE / "work" / "corrected").glob("[!.]*/said.json"))


def danish():
    return [p.parent for p in (HERE / "work").glob("danish/said.json")]


def language(folder):
    return "da" if folder.name == "danish" else "en"


def said(folder):
    return json.loads((folder / "said.json").read_text(encoding="utf8"))


def bare(word):
    return word.strip(".,;:?!\"'()[]")


def proper_names(folder):
    small = {bare(w["w"]) for f in calls() for w in said(f) if w["w"][0].islower()}
    found = {bare(b["w"]) for a, b in pairwise(said(folder)) if not re.search(r"[.?!]$", a["w"])}
    return sorted(w for w in found if re.fullmatch(r"(?:[A-Z][a-z]+){1,3}", w) and len(w) > 2 and w.lower() not in small)


def strangers(folder, count=100):
    found = sorted({n for f in calls() if f != folder for n in proper_names(f)} - set(proper_names(folder)))
    return found[::max(1, len(found) // count)][:count]


def heard(folder, name):
    return json.loads((folder / f"pass_{name}.json").read_text(encoding="utf8"))["words"]


def text_of(words):
    return " ".join(w["w"] for w in words)
