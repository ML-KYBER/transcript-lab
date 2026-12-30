import json
import os
import re
import shutil
from itertools import pairwise

import numpy as np

from .passes import HERE, SR, names, read_wav, ts
from .places import IMPORTANT, find_places, skipped
from .speakers import other_voices, runs

INSTRUCTIONS = os.path.join(HERE, "assets", "instructions.md")
SILENT = 0.33
NEAR = 0.2
PAUSE = 0.6
LONG = 60
SHORT = 15


def ends(word):
    return bool(re.search(r"[.?!]\W*$", word))


def read_draft(work):
    first = names(work)[0]
    with open(os.path.join(work, f"pass_{first}.json"), encoding="utf8") as f:
        words = json.load(f)["words"]
    turns, path = [], os.path.join(work, "speakers.json")
    if os.path.exists(path):
        with open(path, encoding="utf8") as f:
            found = json.load(f)
        if found["ref"] == first and len(found["words"]) == len(words):
            turns = [{"sp": t["sp"], "i0": t["i0"], "i1": t["i1"] + 1} for t in found["turns"]]
    return first, words, turns or [{"sp": "Speaker", "i0": 0, "i1": len(words)}]


def paragraphs(words, i0, i1):
    cuts, start = [i0], i0
    for k in range(i0, i1 - 1):
        size, pause = k + 1 - start, words[k + 1]["s"] - words[k]["e"]
        if ends(words[k]["w"]) and i1 - k - 1 >= SHORT and (size >= 2 * LONG or size >= LONG and pause >= PAUSE):
            cuts.append(k + 1)
            start = k + 1
    return list(pairwise([*cuts, i1]))


def silences(audio, words, turns):
    quiet, opens = np.abs(audio) < 2 / 32768, {t["i0"] for t in turns}
    for k, (a, b) in enumerate(pairwise(words)):
        if re.search(r"[.?!,;:]\W*$", a["w"]) or k + 1 in opens:
            continue
        start = int(a["s"] * SR)
        longest = max(runs(quiet[start:int(b["e"] * SR)]), key=lambda r: r[1] - r[0], default=(0, 0))
        if longest[1] - longest[0] >= SILENT * SR:
            yield k + 1, (start + longest[0]) / SR, (start + longest[1]) / SR


def voices_inside(work, words, turns):
    path = os.path.join(work, "speaker_frames.npz")
    if len({t["sp"] for t in turns}) < 2 or not os.path.exists(path):
        return
    with open(os.path.join(work, "speakers.json"), encoding="utf8") as f:
        marked = json.load(f).get("marked", True)
    with np.load(path) as z:
        L, voiced, who = z["L"], z["voiced"], z["names"].tolist()
    timed = [{"sp": who.index(t["sp"]), "s": words[t["i0"]]["s"], "e": words[t["i1"] - 1]["e"], "t": t} for t in turns]
    for t, k, s, e in other_voices(timed, L, voiced, marked):
        yield next((i for i in range(t["t"]["i0"], t["t"]["i1"]) if words[i]["e"] > s), t["t"]["i1"]), s, e, who[k]


def marks(work):
    first, words, turns = read_draft(work)
    _, _, places = find_places(work)
    others = list(voices_inside(work, words, turns))
    found = [p for p in places if p["listed"]]
    if os.path.exists(os.path.join(work, "audio16k.wav")):
        found += [{"kind": "silence", "i0": i, "i1": i, "t": round(s, 2), "e": round(e, 2)}
                  for i, s, e in silences(read_wav(work), words, turns)
                  if not any(min(abs(start - e), abs(s - end)) < NEAR for _, start, end, _ in others)]
    found += [{"kind": "another voice", "i0": i, "i1": i, "t": round(s, 2), "e": round(e, 2), "who": who} for i, s, e, who in others]
    found.sort(key=lambda p: (p["i0"], p["i1"], p["t"]))
    return first, words, turns, [dict(p, id=k) for k, p in enumerate(found, 1)]


def shown(p):
    head = f"{p['id']} {p['kind']}, {ts(p['t'])}"
    if p["kind"] == "silence":
        return f"[{head}: no sound at all for {p['e'] - p['t']:.1f} s]"
    if p["kind"] == "another voice":
        return f"[{head} to {ts(p['e'])}: {p['who']}]"
    others = {}
    for n in p["differ"]:
        others.setdefault(p["said"][n], []).append(n)
    told = " | ".join(f"{text or 'nothing'} ({', '.join(who)})" for text, who in others.items())
    return f"[{head}: {p['draft'] or 'nothing'} | {told}]"


def marked(words, turns, found):
    at, todo = 0, list(found)
    for t in turns:
        paras = []
        for _, end in paragraphs(words, t["i0"], t["i1"]):
            out = []
            while todo and (todo[0]["i0"] < end or end == len(words)):
                p = todo.pop(0)
                out += [w["w"] for w in words[at:p["i0"]]] + [shown(p)]
                at = max(at, p["i1"])
            out += [w["w"] for w in words[at:end]]
            at = max(at, end)
            if out:
                paras.append(" ".join(out))
        yield t, paras


def draft_text(words, turns):
    out = []
    for t in turns:
        out.append(f"# {t['sp']}")
        for a, b in paragraphs(words, t["i0"], t["i1"]):
            text = " ".join(w["w"] + ("\n" if ends(w["w"]) else "") for w in words[a:b]).replace("\n ", "\n").rstrip()
            out += [re.sub(r"^#", " #", text, flags=re.M), ""]
    return "\n".join(out)


def worksheet_text(work, first, words, turns, found):
    kinds = [(kind, [str(p["id"]) for p in found if p["kind"] == kind]) for kind in IMPORTANT]
    out = ["# Worksheet", "",
           f"The draft is the text of {first}, and nothing in it is checked. {len(found)} places are marked, like this:", "",
           "[12 number, 31:07.4: 30 | 13 (pk3, wv3) | nothing (qw3)]", "",
           "After the kind comes the time. The draft's own words are next, then what the other passes heard. "
           "The most important kinds first:", ""]
    out += [f"- {kind}: {', '.join(ids)}" for kind, ids in kinds if ids]
    gone = [f"{n} skipped {ts(s)} to {ts(e)}, so it has no say there." for n, s, e in skipped(work)]
    out += ["", *gone] if gone else []
    for t, paras in marked(words, turns, found):
        out += ["", f"## {t['sp']}, {ts(words[t['i0']]['s'])}", "", "\n\n".join(paras)]
    return "\n".join(out) + "\n"


def write(work):
    first, words, turns, found = marks(work)
    for name, text in (("draft.txt", draft_text(words, turns)), ("worksheet.md", worksheet_text(work, first, words, turns, found))):
        with open(os.path.join(work, name), "w", encoding="utf8") as f:
            f.write(text)
    shutil.copyfile(INSTRUCTIONS, os.path.join(work, "instructions.md"))
    return len(found)
