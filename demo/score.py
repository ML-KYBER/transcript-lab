import argparse
import difflib
import html
import json
import os
import re
import zipfile
from collections import Counter

import numpy as np

from transcript_lab.passes import SR, in_digits, load_all, norm, read_final, read_wav
from transcript_lab.places import differing
from transcript_lab.platform_check import report

HERE = os.path.dirname(os.path.abspath(__file__))
PASSES = {"co2": "Cohere Transcribe 2.0", "pk3": "Parakeet v3", "wv3": "Whisper large-v3", "qw3": "Qwen3-ASR 1.7B"}
NAMES = ["Lumavik", "Kestrana", "Lindqvist", "Dahl", "Okafor", "Harbour Street Research", "Sara", "Calder Finch", "Aalborg"]


def path(*parts):
    return os.path.join(HERE, *parts)


def docx_turns(docx):
    x = zipfile.ZipFile(docx).read("word/document.xml").decode("utf8")
    turns = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S):
        text = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))).strip()
        if not text or re.search(r'<w:pStyle w:val="[^"]*(Heading|Title)', p):
            continue
        label = re.match(r"^(.+?)\s*\(\d\d:\d\d(:\d\d)?\s*-\s*\d\d:\d\d(:\d\d)?\)$", text)
        if "<w:b/>" in p and label:
            turns.append({"sp": label.group(1), "paras": []})
        elif turns:
            turns[-1]["paras"].append(text)
    return turns


class Text:
    def __init__(self, tokens, raw="", turns=None):
        self.tokens, self.raw, self.turns = tokens, raw, turns
        self.norm = " ".join(n for n, _ in tokens)

    @classmethod
    def from_turns(cls, turns, cast):
        for t in turns:
            near = difflib.get_close_matches(t["sp"], cast, n=1, cutoff=0.5)
            t["who"] = near[0] if near else t["sp"]
        tokens = [(n, t["who"]) for t in turns for p in t["paras"] for n in norm(p)]
        return cls(tokens, " ".join(p for t in turns for p in t["paras"]), turns)

    @classmethod
    def from_pass(cls, words):
        raw, seen = [], None
        for w in words:
            if (w["s"], w["raw"]) != seen:
                raw.append(w["raw"])
                seen = (w["s"], w["raw"])
        return cls([(w["n"], None) for w in words], " ".join(raw))

    def said(self, who, text):
        want = norm(text)
        return self.turns is not None and any(t["who"] == who and [n for p in t["paras"] for n in norm(p)] == want for t in self.turns)

    def between(self, who, text, around):
        if self.turns is None:
            return None
        want = norm(text)
        for k in range(1, len(self.turns) - 1):
            t = self.turns[k]
            if t["who"] == who and [n for p in t["paras"] for n in norm(p)] == want:
                if self.turns[k - 1]["who"] == around == self.turns[k + 1]["who"]:
                    return True
        return False


def edits(ref, hyp):
    ids = {w: k for k, w in enumerate({*ref, *hyp})}
    said, steps = np.array([ids[w] for w in hyp], dtype=int), np.arange(len(hyp) + 1)
    d = np.zeros((len(ref) + 1, len(hyp) + 1), dtype=np.int32)
    d[0] = steps
    for i, w in enumerate(ref, 1):
        d[i, 0] = i
        d[i, 1:] = np.minimum(d[i - 1, :-1] + (said != ids[w]), d[i - 1, 1:] + 1)
        d[i] = np.minimum.accumulate(d[i] - steps) + steps
    i, j, pairs = len(ref), len(hyp), []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i, j] == d[i - 1, j - 1] + (ref[i - 1] != hyp[j - 1]):
            pairs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i > 0 and d[i, j] == d[i - 1, j] + 1:
            pairs.append((i - 1, None))
            i -= 1
        else:
            pairs.append((None, j - 1))
            j -= 1
    pairs.reverse()
    return pairs


def word_errors(key, text):
    ref, hyp = in_digits(key.norm).split(), in_digits(text.norm).split()
    pairs = edits(ref, hyp)
    sub = sum(1 for i, j in pairs if i is not None and j is not None and ref[i] != hyp[j])
    dele = sum(1 for i, j in pairs if j is None)
    ins = sum(1 for i, j in pairs if i is None)
    return {"substitutions": sub, "deletions": dele, "insertions": ins, "errors": sub + dele + ins,
            "wer": round((sub + dele + ins) / len(ref), 4)}


def misses(key, text):
    ref, hyp = [n for n, _ in key.tokens], [n for n, _ in text.tokens]
    out, cur = [], None
    for i, j in edits(ref, hyp):
        same = i is not None and j is not None and ref[i] == hyp[j]
        if same:
            cur = None
            continue
        if cur is None:
            at = i if i is not None else len(ref)
            cur = {"before": " ".join(ref[max(0, at - 4):at]), "key": [], "text": []}
            out.append(cur)
        if i is not None:
            cur["key"].append(ref[i])
        if j is not None:
            cur["text"].append(hyp[j])
    return [{"before": m["before"], "key": " ".join(m["key"]), "text": " ".join(m["text"])} for m in out]


def right_speaker(key, text):
    pairs = edits([n for n, _ in key.tokens], [n for n, _ in text.tokens])
    right = sum(1 for i, j in pairs if i is not None and j is not None and key.tokens[i][1] == text.tokens[j][1])
    return {"right": right, "words": len(key.tokens), "share": round(right / len(key.tokens), 4)}


def wrong_places(want, got):
    places, i_at, j_at = [], 0, 0
    for i, j in edits(want, got):
        i_next, j_next = i_at if i is None else i + 1, j_at if j is None else j + 1
        if i is None or j is None or want[i] != got[j]:
            if places and places[-1][1] == i_at and places[-1][3] == j_at:
                places[-1][1], places[-1][3] = i_next, j_next
            else:
                places.append([i_at, i_next, j_at, j_next])
        i_at, j_at = i_next, j_next
    return places


def agreement(key, passes):
    first, *others = passes
    want, got = [n for n, _ in key.tokens], [w["n"] for w in passes[first]]
    listed = [(s, e) for s, e, *_ in differing(passes[first], {n: passes[n] for n in others}, others)]
    places = [p for p in wrong_places(want, got) if in_digits(" ".join(want[p[0]:p[1]])) != in_digits(" ".join(got[p[2]:p[3]]))]
    hidden = [p for p in places if not any(s < max(p[3], p[2] + 1) and max(e, s + 1) > p[2] for s, e in listed)]
    return {"reference": first, "wrong_places": len(places), "where_another_pass_differs": len(places) - len(hidden),
            "shared_by_all": [{"before": " ".join(want[max(0, i0 - 4):i0]), "key": " ".join(want[i0:i1]),
                               "heard": " ".join(got[j0:j1])} for i0, i1, j0, j1 in hidden]}


def voices_found(key, run):
    words = [(n, w["sp"]) for w in run["words"] for n in norm(w["w"])]
    pairs = edits([n for n, _ in key.tokens], [n for n, _ in words])
    said, people = Counter((words[j][1], key.tokens[i][1]) for i, j in pairs if i is not None and j is not None), {}
    for (voice, person), _ in said.most_common():
        if voice not in people and person not in people.values():
            people[voice] = person
    return {**right_speaker(key, Text([(n, people.get(voice)) for n, voice in words])), "voices": len(run["speakers"]), "people": people}


def mentions(text):
    return [len(re.findall(rf"\b{n}\b", text)) for n in NAMES]


def style(key_turns, text_turns):
    a = [w for t in key_turns for p in t["paras"] for w in p.split()]
    b = [w for t in text_turns for p in t["paras"] for w in p.split()]
    ops = difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes()
    return {"words_written_differently": sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in ops if tag != "equal"),
            "paragraphs": {"key": sum(len(t["paras"]) for t in key_turns), "final": sum(len(t["paras"]) for t in text_turns)}}


def has(text, phrase):
    return f" {' '.join(norm(phrase))} " in f" {text.norm} "


KEY_MENTIONS = mentions(" ".join(p for t in read_final(path("key", "clean.txt")) for p in t["paras"]))
TRAPS = [
    ("gate", "the syllable the noise gate cut: \"unchanged\", not \"changed\"",
     lambda t: has(t, "the margin guidance is unchanged")),
    ("names", "nine names spelled the way the company spells them, at every mention",
     lambda t: f"{sum(1 for have, want in zip(mentions(t.raw), KEY_MENTIONS, strict=True) if have >= want)} of {len(NAMES)}"),
    ("restart", "a restart dropped: \"and we saw growth\"",
     lambda t: has(t, "and we saw growth") and not has(t, "we we saw")),
    ("correction", "a self-correction kept, the slip dropped: \"a margin of 15%\"",
     lambda t: has(t, "a margin of 15%") and not has(t, "14 sorry")),
    ("filler", "a filler that sounds like a word: \"The third quarter\", not \"Our third quarter\"",
     lambda t: has(t, "good morning the third quarter was")),
    ("q1", "notation: Q1 '27", lambda t: "Q1 '27" in t.raw or "Q1 \u201927" in t.raw),
    ("usd", "notation: USD 30 million", lambda t: "USD 30 million" in t.raw),
    ("dollars", "notation: $32 million", lambda t: "$32 million" in t.raw),
    ("figures", "two figures: 1.24 billion and a little under 12%",
     lambda t: has(t, "1.24 billion euros for the first time") and has(t, "a little under 12%")),
    ("meaning", "a small word that carries the meaning: \"we do not see a risk\"", lambda t: has(t, "we do not see a risk")),
    ("invented", "no sentence that nobody said", lambda t: not has(t, "the hard work of the whole team")),
    ("ending", "no words after the call has ended", lambda t: t.norm.endswith("have a good day")),
    ("overlap", "the question spoken over the end of an answer, under the analyst",
     lambda t: None if t.turns is None else t.said("Tom Okafor", "And is that at group margin?")),
    ("okay", "an interjection inside an answer: \"Okay.\" under the analyst",
     lambda t: t.between("Tom Okafor", "Okay.", "Marcus Lindqvist")),
    ("right", "an interjection inside an answer: \"Right.\" under the analyst",
     lambda t: t.between("Sara Whitfield", "Right.", "Helena Brandt")),
]


SHOWS = [
    r"Helena Brandt +01:01\.6-01:36\.6", r"Marcus Lindquist +.*\n +01:38\.8-02:52\.9", r"05:25\.5-05:46\.8",
    r"missing \(\d\)\n.*: Okay\.", r"missing \(\d\)\n.*\n.*: Right\.", r"04:01\.9-04:03\.2",
    r"nobody said \(1\)\n.*hard work of the whole team", r"1\.42  <-  1\.24", r"14%,  <-  14, sorry, 15%,",
    r"20%\.  <-  12%\.", r"unchanged", r"\(nothing\)  <-  not", r"and Service / revenue was", r"continues to be strong",
    r"is driven by  <-  comes from", r"therefore  <-  \(nothing\)", r"Lumovic\.  <-  Lumavik\.", r"2027\.  <-  27\.",
]


def platform_check():
    found = "\n".join(report(path("job", "work"), path("call", "platform-transcript.docx")))
    errors = json.load(open(path("key", "platform-errors.json"), encoding="utf8"))
    missed = [e["what"] for e, shows in zip(errors, SHOWS, strict=True) if not re.search(shows, found)]
    return {"planted": len(errors), "found": len(errors) - len(missed), "missed": missed,
            "wrong_at_least": int(re.search(r"At least (\d+) words", found)[1])}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score the platform transcript, the four passes and the finished "
                                 "transcript of the demo against the answer key.")
    ap.add_argument("--out", default=path("results.json"))
    a = ap.parse_args(argv)
    timeline = json.load(open(path("key", "timeline.json"), encoding="utf8"))
    cast = [c["name"] for c in timeline["cast"].values()]
    clean = Text.from_turns(read_final(path("key", "clean.txt")), cast)
    spoken = Text.from_turns(read_final(path("key", "spoken.txt")), cast)
    texts = {"platform": Text.from_turns(docx_turns(path("call", "platform-transcript.docx")), cast)}
    passes = load_all(path("job", "work"))
    for name, words in passes.items():
        texts[name] = Text.from_pass(words)
    texts["final"] = Text.from_turns(read_final(path("job", "final.txt")), cast)
    voices = json.load(open(path("job", "work", "speakers.json"), encoding="utf8"))
    secs = {n: json.load(open(path("job", "work", f"pass_{n}.json"), encoding="utf8"))["secs"] for n in passes}
    out = {
        "key_words": {"spoken": len(spoken.tokens), "clean": len(clean.tokens)},
        "asr": {"audio_seconds": round(len(read_wav(path("job", "work"))) / SR, 1), "seconds": secs,
                "total": round(sum(secs.values()), 1)},
        "verbatim": {n: word_errors(spoken, texts[n]) for n in passes},
        "clean": {n: word_errors(clean, t) for n, t in texts.items()},
        "agreement": agreement(spoken, passes),
        "speakers": {"platform": right_speaker(clean, texts["platform"]), "found": voices_found(spoken, voices),
                     "final": right_speaker(clean, texts["final"])},
        "traps": [{"id": i, "what": what, "results": {n: test(t) for n, t in texts.items()}} for i, what, test in TRAPS],
        "platform_check": platform_check(),
        "final_misses": misses(clean, texts["final"]),
        "final_style": style(read_final(path("key", "clean.txt")), read_final(path("job", "final.txt"))),
        "labels": {"platform": "Platform transcript", **PASSES, "final": "Finished transcript"},
    }
    json.dump(out, open(a.out, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(f"key: {out['key_words']['spoken']} words as spoken, {out['key_words']['clean']} words clean")
    print(f"four passes: {out['asr']['total']} s of model time for {out['asr']['audio_seconds']} s of audio\n")
    print("word error rate against what was said:")
    for n in passes:
        r = out["verbatim"][n]
        print(f"  {PASSES[n]:22s} {r['wer']:6.1%}  ({r['errors']} errors)")
    g = out["agreement"]
    print(f"\n{PASSES[g['reference']]} is wrong in {g['wrong_places']} places; "
          f"in {g['where_another_pass_differs']} of them another pass differs")
    for h in g["shared_by_all"]:
        print(f"  all four agree and are wrong: ...{h['before']} [{h['key']}] -> [{h['heard']}]")
    print("\nword error rate against the clean transcript:")
    for n, r in out["clean"].items():
        print(f"  {out['labels'][n]:22s} {r['wer']:6.1%}  ({r['errors']} errors)")
    print("\nwords under the right speaker:")
    for n, r in out["speakers"].items():
        print(f"  {n:14s} {r['share']:6.1%}  ({r['right']} of {r['words']})")
    print(f"  tlab asr found {out['speakers']['found']['voices']} voices by itself")
    cols = list(texts)
    print("\ntraps:" + " " * 68 + "  ".join(f"{c:>8s}" for c in cols))
    show = {True: "yes", False: "no", None: "n/a"}
    for t in out["traps"]:
        print(f"  {t['what'][:70]:70s}  " + "  ".join(f"{show.get(t['results'][c], t['results'][c]):>8s}" for c in cols))
    c = out["platform_check"]
    print(f"\ntlab compare --platform shows {c['found']} of the {c['planted']} errors planted in the platform's transcript"
          f"{', not: ' + '; '.join(c['missed']) if c['missed'] else ''}")
    s = out["final_style"]
    print(f"\npunctuation and capitals: {s['words_written_differently']} words written differently from the key; "
          f"{s['paragraphs']['final']} paragraphs against the key's {s['paragraphs']['key']}")
    print(f"\n{len(out['final_misses'])} places where the finished transcript differs from the key:")
    for m in out["final_misses"]:
        print(f"  ...{m['before']} [{m['key']}] -> [{m['text']}]")


if __name__ == "__main__":
    main()
