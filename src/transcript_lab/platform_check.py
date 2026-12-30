import re
from collections import Counter
from itertools import groupby

from .passes import align, given_words, plain, platform_turns, platform_words, ts
from .places import find_places
from .worksheet import read_draft

MANY = 4
TITLES = {
    "number": "Numbers", "not": "A \"not\" lost or added", "name": "Names and terms", "invented": "Words nobody said",
    "missing": "Words left out", "word": "Other words", "small word": "Small words", "notation": "Written in another way, not counted",
}


def bare(text):
    t = re.sub(r"\b(?:the )?(\d+)(?:st|nd|rd|th)(?: of)?\b", r"\1", plain(text))
    return re.sub(r"\b([qh][1-4]) 20(?=\d\d\b)", r"\1 ", t)


def in_place(p, name):
    return bare(" ".join([*p["pre"].split()[-1:], p[name]]))


def verdict(texts, given):
    heard = [text for name, text in texts.items() if name != "pl"]
    told, votes = texts["pl"], Counter(heard)
    named = {text: len(given & set(text.split()) - set(told.split())) for text in heard}
    best = max(heard, key=lambda text: (named[text], votes[text]))
    return best if named[best] or (told not in votes and votes[best] > 1) else None


def wrong_words(told, said):
    ops = align(*([{"n": n} for n in text.split()] for text in (told, said)))
    return sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in ops if tag != "equal")


def apart(told, said):
    told, said, before, after = told.split(), said.split(), [], []
    while told and said and told[0] == said[0]:
        before.append(told.pop(0))
        said.pop(0)
    while told and said and told[-1] == said[-1]:
        after.insert(0, told.pop())
        said.pop()
    return tuple(" ".join(part) for part in (told, said, before, after))


def word_errors(work, words):
    _, ref, places = find_places(work, platform=words, count_platform=True)
    given, found = given_words(work), []
    for p in places:
        if "pl" not in p["differ"]:
            continue
        texts = {n: in_place(p, n) for n in ("ref", *p["said"])}
        passes, told = [n for n in texts if n != "pl"], texts["pl"]
        best, kind = verdict(texts, given), p["kind"]
        if best is None:
            if told not in [texts[n] for n in passes] or plain(p["pl"]) in [plain(p[n]) for n in passes]:
                continue
            best, kind = told, "notation"
        said = next(p["draft"] if n == "ref" else p["said"][n] for n in passes if texts[n] == best)
        more = len(told.split()) - len(best.split())
        wrote, said, before, after = apart(p["said"]["pl"], said)
        found.append({"t": p["t"], "kind": "invented" if more >= MANY else "missing" if more <= -MANY else kind,
                      "platform": wrote, "spoken": said, "pre": f"{p['pre']} {before}".strip(), "post": f"{after} {p['post']}".strip(),
                      "words": wrong_words(told, best)})
    return ref, found


def stretches(words, ref, told, turns):
    owner = {k: n for n, t in enumerate(turns) for k in range(t["i0"], t["i1"])}
    pairs = [(ref[i1 + d], told[words[j1 + d]["turn"]]["sp"]) for tag, i1, i2, j1, _ in align(ref, words) if tag == "equal"
             for d in range(i2 - i1)]
    for (label, n), group in groupby(pairs, key=lambda x: (x[1], owner[x[0]["k"]])):
        heard = [w for w, _ in group]
        yield {"label": label, "turn": n, "voice": turns[n]["sp"], "s": heard[0]["s"], "e": heard[-1]["e"],
               "words": list({w["k"]: w["raw"] for w in heard}.values())}


def report(work, docx):
    told, words = platform_turns(docx), platform_words(docx)
    ref, wrong = word_errors(work, words)
    _, raw, turns = read_draft(work)
    n, count = sum(e["words"] for e in wrong), len({w["k"] for w in words})
    yield f"The platform's transcript: {count} words in {len(told)} turns"
    yield (f"At least {n} words are wrong ({n / max(1, count):.1%}). Counted are the places where no pass agrees with the platform "
           "and at least two agree with each other, and the names you gave.")
    for kind, title in TITLES.items():
        rows = [e for e in wrong if e["kind"] == kind]
        if rows:
            yield f"\n{title} ({len(rows)})"
        for e in rows:
            yield f"  {ts(e['t'])}  {e['platform'] or '(nothing)'}  <-  {e['spoken'] or '(nothing)'}   ...{e['pre']} [] {e['post']}..."
    if len(turns) > 1:
        yield from who_speaks(told, turns, raw, list(stretches(words, ref, told, turns)))
    broken = [(t, a, b) for t in told for a, b in zip(t["paras"], t["paras"][1:], strict=False) if not re.search(r"[.?!:]\W*$", a)]
    if broken:
        yield f"\nParagraphs broken in the middle of a sentence ({len(broken)})"
    for t, a, b in broken:
        yield f"  {ts(t['s'])}  {t['sp']}: ...{' '.join(a.split()[-5:])} / {' '.join(b.split()[:5])}..."


def who_speaks(told, turns, raw, found):
    spoke = Counter()
    for r in found:
        spoke[r["label"], r["voice"]] += len(r["words"])
    several = [x for x in dict.fromkeys(t["sp"] for t in told) if sum(n >= MANY for (label, _), n in spoke.items() if label == x) > 1]
    if several:
        yield f"\nOne name for several voices ({len(several)})"
    for label in several:
        rows = [r for r in found if r["label"] == label and spoke[label, r["voice"]] >= MANY]
        for k, (voice, group) in enumerate(groupby(rows, key=lambda r: r["voice"])):
            group = list(group)
            said = " ".join(w for r in group for w in r["words"][:6])
            yield f"  {label if not k else '':20s}  {ts(group[0]['s'])}-{ts(group[-1]['e'])}  {voice}: {' '.join(said.split()[:6])}..."
    there = {r["turn"] for r in found}
    lost = [t for n, t in enumerate(turns) if n not in there and t["i1"] > t["i0"]]
    if lost:
        yield f"\nRemarks that are missing ({len(lost)})"
    for t in lost:
        yield f"  {ts(raw[t['i0']]['s'])}  {t['sp']}: {' '.join(w['w'] for w in raw[t['i0']:t['i1']][:12])}"
