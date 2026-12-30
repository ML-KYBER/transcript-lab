import argparse
import os
import re
import sys

from .passes import final_of
from .timing import time_words, timed

LEAD, HOLD, GAP, NEAR = 0.08, 0.30, 0.04, 0.25
SHORTEST, LONGEST, FASTEST = 1.2, 7.0, 20
LINE = 42
JOINS = set("and but or so because which that who when where while if as than to of for with from in on at by about into over after "
            "before until og men eller så fordi som der at når hvor mens hvis til af for med fra i på ved om efter før".split())
LEANS = JOINS | set("the a an our your their his her its my this these is are was were not no "
                    "en et den det de vores min din er var ikke".split())


def full_stop(word):
    return bool(re.search(r"[.?!]\W*$", word["w"]))


def broken_after(words, k):
    if k + 1 >= len(words) or full_stop(words[k]):
        return 0
    here, there = words[k]["w"], words[k + 1]["w"]
    if re.search(r"[,;:]\W*$", here):
        return 1
    if here[0].isdigit() or here.lower() in LEANS or (here[0].isupper() and there[0].isupper()):
        return 12
    joins = there.lower() in JOINS
    return (6 if joins else 9) - min(2, 4 * max(0, words[k + 1]["s"] - words[k]["e"]))


def line_break(words, after, i, k, size):
    first, breaks = -1, []
    for j in range(i, k):
        first += len(words[j]["w"]) + 1
        if first <= LINE and size - first - 1 <= LINE:
            breaks.append(after[j])
    return min(breaks, default=None)


def cost(words, after, i, k):
    part = words[i:k + 1]
    size, seconds = sum(len(w["w"]) + 1 for w in part) - 1, part[-1]["e"] - part[0]["s"]
    inside = line_break(words, after, i, k, size) if size > LINE else 0
    if k > i and (inside is None or seconds > LONGEST):
        return None
    fast = max(0, size / max(seconds + LEAD + HOLD, 0.2) - FASTEST) / 5
    open_ends = (i > 0 and not full_stop(words[i - 1])) + (not full_stop(part[-1]))
    mixed = 4 * open_ends if any(full_stop(w) for w in part[:-1]) else 0
    return 2 + after[k] + (inside or 0) / 3 + mixed + fast + (3 if size < 12 else 0) + (3 if seconds < 0.8 else 0)


def split(words):
    after = [broken_after(words, k) for k in range(len(words))]
    best = [(0, 0)] + [(float("inf"), 0)] * len(words)
    for i in range(len(words)):
        for k in range(i, len(words)):
            c = cost(words, after, i, k)
            if c is None:
                break
            if best[i][0] + c < best[k + 1][0]:
                best[k + 1] = best[i][0] + c, i
    cues, end = [], len(words)
    while end:
        cues.insert(0, words[best[end][1]:end])
        end = best[end][1]
    return cues


def lines(text):
    if "|" in text:
        return [part.strip() for part in text.split("|")]
    if len(text) <= LINE:
        return [text]
    words = [{"w": w, "s": 0, "e": 0} for w in text.split()]

    def uneven(k):
        a, b = (len(" ".join(w["w"] for w in part)) for part in (words[:k], words[k:]))
        over = max(0, max(a, b) - LINE)
        return over * 100 + abs(a - b) / 5 + broken_after(words, k - 1) + (20 if len(words) - k == 1 else 0)

    k = min(range(1, len(words)), key=uneven, default=0)
    return [" ".join(w["w"] for w in part) for part in (words[:k], words[k:]) if part]


def times(cues):
    out = [[max(0.0, c[0]["s"] - LEAD), c[-1]["e"] + HOLD] for c in cues]
    for a, b in zip(out, [*out[1:], [float("inf")] * 2], strict=True):
        b[0] = max(b[0], a[0] + 0.5)
        if b[0] - a[1] < NEAR:
            a[1] = b[0] - GAP
        a[1] = max(a[1], min(a[0] + SHORTEST, b[0] - GAP))
    return out


def stamp(t, mark):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{mark}{ms % 1000:03d}"


def write(path, texts, spans):
    rows = [(stamp(a, ","), stamp(b, ","), "\n".join(lines(text))) for (a, b), text in zip(spans, texts, strict=True)]
    with open(path + ".srt", "w", encoding="utf8") as f:
        f.write("\n".join(f"{n}\n{a} --> {b}\n{text}\n" for n, (a, b, text) in enumerate(rows, 1)))
    with open(path + ".vtt", "w", encoding="utf8") as f:
        f.write("WEBVTT\n\n" + "\n".join(f"{a.replace(',', '.')} --> {b.replace(',', '.')}\n{text}\n" for a, b, text in rows))


def read_lines(path):
    with open(path, encoding="utf-8-sig") as f:
        return [line.strip() for line in f if line.strip()]


def subtitles(work, final=None, own=None):
    if own:
        rows = read_lines(own)
        words = time_words(work, [{"w": w, "row": n} for n, row in enumerate(rows) for w in row.replace("|", " ").split()])
        return rows, times([[w for w in words if w["row"] == n] for n in range(len(rows))])
    turns, words = timed(work, final_of(work, final))
    cues = [c for t in range(len(turns)) for c in split([w for w in words if w["turn"] == t])]
    return [" ".join(w["w"] for w in c) for c in cues], times(cues)


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Make subtitles from the final transcript, with the times of the passes. "
                                 "Writes WORK/subtitles.srt and WORK/subtitles.vtt, and WORK/subtitles.txt with one line per subtitle, "
                                 "to edit or to translate. Subtitles made from a file of yours get its name.")
    ap.add_argument("work")
    ap.add_argument("final", nargs="?", help="default WORK/final.txt")
    ap.add_argument("--split", default=None, help="your own subtitles instead: a text file with one line each, | for a line break")
    ap.add_argument("--translation", default=None, help="a text file with one line per subtitle, which get the same times")
    a = ap.parse_args(argv)
    texts, spans = subtitles(a.work, a.final, a.split)
    path = os.path.splitext(a.split)[0] if a.split else os.path.join(a.work, "subtitles")
    if not a.split:
        with open(path + ".txt", "w", encoding="utf8") as f:
            f.write("\n".join(" | ".join(lines(text)) for text in texts) + "\n")
    if a.translation:
        texts, path, count = read_lines(a.translation), os.path.splitext(a.translation)[0], len(texts)
        if len(texts) != count:
            sys.exit(f"{a.translation} has {len(texts)} lines and there are {count} subtitles")
    write(path, texts, spans)
    speed = [len(text.replace("|", "")) / (b - s) for text, (s, b) in zip(texts, spans, strict=True)]
    print(f"{len(texts)} subtitles -> {path}.srt and {path}.vtt")
    print(f"{sum(v > FASTEST for v in speed)} of them ask for more than {FASTEST} characters a second")


if __name__ == "__main__":
    main()
