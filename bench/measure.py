import difflib
import itertools
import json
import runpy
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from disputes import places
from run import CANDIDATES, CROWDED, DANISH, FOUR, LONG, NAMED
from text import calls, corrected, danish, heard, language, proper_names, said, strangers, text_of, tokens

from transcript_lab.passes import SR, align, norm, read_wav

HERE = Path(__file__).resolve().parent
NEAR = 2
edits = runpy.run_path(str(HERE.parent / "demo" / "score.py"))["edits"]
SETS = {
    "the four passes": FOUR,
    "version 1.1": ("pk2", "pk3", "wv3", "wtu"),
    "Parakeet Ultra for v3": ("co2", "pku", "wv3", "qw3"),
    "Parakeet v2 for v3": ("co2", "pk2", "wv3", "qw3"),
    "Whisper turbo for large-v3": ("co2", "pk3", "wtu", "qw3"),
}


def cells(ref, hyp):
    words, gaps, at = [""] * len(ref), [[] for _ in range(len(ref) + 1)], 0
    for i, j in edits(ref, hyp):
        if i is None:
            gaps[at].append(hyp[j])
        else:
            at, words[i] = i + 1, "" if j is None else hyp[j]
    for i, w in enumerate(ref):
        if w == "inaudible":
            words[i], gaps[i], gaps[i + 1] = w, [], []
    return [" ".join(gaps[0])] + [x for w, g in zip(words, gaps[1:], strict=True) for x in (w, " ".join(g))]


def wrong(got, want):
    return 0 if got == want else max(1, len(got.split()))


def errors(group, call):
    out = Counter()
    for want, got, *others in zip(call["said"], *(call[n] for n in group), strict=True):
        n, differ = wrong(got, want), sum(x != got for x in others)
        out.update(draft=n, shared=n * (differ == 0), unlisted=n * (differ < 2))
    return out


def in_common(a, b, table):
    both = sum(wrong(x, w) for c in table.values() for w, x, y in zip(c["said"], c[a], c[b], strict=True) if x == y)
    return {"errors": both, f"of_{a}": round(both / sum(errors((a,), c)["draft"] for c in table.values()), 3),
            f"of_{b}": round(both / sum(errors((b,), c)["draft"] for c in table.values()), 3)}


def names_right(name, table):
    pairs = [(w, x) for c in table.values() for w, x in zip(c["said"][1::2], c[name][1::2], strict=True) if w in c["names"]]
    return sum(w == x for w, x in pairs)


def four_of(folder):
    return DANISH if language(folder) == "da" else FOUR


def strangers_written(folder):
    given, told = set(tokens(" ".join(strangers(folder)))), set(tokens(text_of(said(folder))))
    return sum(w in given - told for w in tokens(text_of(heard(folder, CROWDED))))


def counted(folder, group=None):
    found = places(folder, group or four_of(folder))
    return Counter(all=len(found), two=sum(len(p["differ"]) > 1 for p in found), listed=sum(p["listed"] for p in found))


def written(folder, words):
    return tokens(text_of(words), language(folder))


def word_errors(folder, name):
    ref = written(folder, said(folder))
    call = {"said": [""] + [x for w in ref for x in (w, "")], name: cells(ref, written(folder, heard(folder, name)))}
    return errors((name,), call)["draft"]


def agreed(folder):
    want = written(folder, said(folder))
    passes = [cells(want, written(folder, heard(folder, n)))[1::2] for n in four_of(folder)]
    same = [(right, got[0]) for right, *got in zip(want, *passes, strict=True) if len(set(got)) == 1]
    return Counter(words=len(same), wrong=sum(a != b for a, b in same))


def positions(ref, hyp):
    out, at = [0], 0
    for i, j in edits(ref, hyp):
        if i is not None:
            out += [at, at] if j is None else [j, j + 1]
        at = at if j is None else j + 1
    return out


def word_numbers(folder, words, found):
    alone, out, last = [(t, k) for k, w in enumerate(words) for t in written(folder, [w])], [], 0
    for _, i1, i2, j1, j2 in difflib.SequenceMatcher(a=found, b=[t for t, _ in alone], autojunk=False).get_opcodes():
        for d in range(i2 - i1):
            last = alone[min(j1 + d, j2 - 1)][1] if j2 > j1 else last
            out.append(last)
    return [*out, len(words)]


def shown(folder):
    four, want, out = four_of(folder), written(folder, said(folder)), Counter()
    words, found = heard(folder, four[0]), places(folder, four)
    mine = written(folder, words)
    draft, *others = (cells(want, written(folder, heard(folder, n))) for n in four)
    numbers, lines = word_numbers(folder, words, mine), [""] + [x for w in want for x in (w, "")]
    for k, (right, at) in enumerate(zip(lines, positions(want, mine), strict=True)):
        n = wrong(draft[k], right)
        if n and any(o[k] == right for o in others):
            near = [p for p in found if p["i0"] - NEAR <= numbers[at] < max(p["i1"], p["i0"] + 1) + NEAR]
            out.update(another_pass_is_right=n, every_place=n * bool(near), listed=n * any(p["listed"] for p in near),
                       two_or_more=n * any(len(p["differ"]) > 1 for p in near))
    return out


def the_list(folders, minutes, each):
    errors, found = (sum(each(f, folders), Counter()) for f in (shown, counted))
    return {"errors": dict(errors), "places_an_hour": {k: round(60 * n / minutes) for k, n in found.items()}}


def clock(folder, name):
    want = [{"n": n, "s": w["s"]} for w in said(folder) if w["s"] is not None for n in norm(w["w"])]
    have = [{"n": n, "s": w["s"]} for w in heard(folder, name) for n in norm(w["w"])]
    pairs = [(want[i1 + d], have[j1 + d]) for tag, i1, i2, j1, _ in align(want, have) if tag == "equal" for d in range(i2 - i1)]
    return [off for off in (abs(a["s"] - b["s"]) for a, b in pairs) if off < 5]


def share(rows):
    rows = list(rows)
    return {"places": len(rows), "right": sum(rows)}


def settled(items):
    rows = []
    for j in items:
        ranked = {n: j["scores"][n][:2] for n in ("wv3", "wtu", "qw3")}
        most = sorted(zip(j["heard_by"], j["candidates"], strict=True), key=lambda x: -len(x[0]))
        rest = list(zip(j["heard_by"][1:], j["candidates"][1:], strict=True))
        rows.append({"lead": {n: a[0] - b[0] for n, (a, b) in ranked.items()}, "right": j["right"], "draft": j["candidates"][0],
                     **{n: a[1] for n, (a, _) in ranked.items()},
                     "most": most[0][1] if len(most[0][0]) > len(most[1][0]) else None, "votes": len(most[0][0]),
                     "others": next((c for by, c in rest if len(by) > 1), None),
                     "alone": rest[0][0][0] if len(rest) == 1 and len(rest[0][0]) == 1 else None, "theirs": rest[0][1]})

    def of(choice, test=lambda r: True):
        return share(r[choice] == r["right"] for r in rows if test(r))

    def against(choice, test=lambda r: True):
        left = [r for r in rows if r[choice] not in (None, r["draft"]) and test(r)]
        return share(r[choice] == r["right"] for r in left) | {"draft_right": sum(r["draft"] == r["right"] for r in left)}

    def same(r, *names):
        return len({r[n] for n in names}) == 1

    def clear(r):
        return min(r["lead"]["wv3"], r["lead"]["qw3"]) >= 3

    return {
        "one_score": {n: {"all": of(n), "leads by less than 3": of(n, lambda r, n=n: r["lead"][n] < 3),
                          "leads by 3 to 6": of(n, lambda r, n=n: 3 <= r["lead"][n] < 6),
                          "leads by 6 or more": of(n, lambda r, n=n: r["lead"][n] >= 6)} for n in ("wv3", "wtu", "qw3")},
        "keep_the_draft": of("draft"),
        "both_scores_for_the_draft": of("draft", lambda r: same(r, "wv3", "qw3", "draft")),
        "both_whispers_agree": of("wv3", lambda r: same(r, "wv3", "wtu")),
        "both_scores_agree": of("qw3", lambda r: same(r, "wv3", "qw3")),
        "both_scores_agree_by_3": of("qw3", lambda r: same(r, "wv3", "qw3") and clear(r)),
        "three_passes_against_one": of("most", lambda r: r["votes"] == 3),
        "most_passes_and_both_scores": of("qw3", lambda r: same(r, "wv3", "qw3", "most")),
        "most_passes_and_both_scores_by_3": of("qw3", lambda r: same(r, "wv3", "qw3", "most") and clear(r)),
        "both_scores_against_three_passes": of("qw3", lambda r: same(r, "wv3", "qw3") and r["votes"] == 3 and not same(r, "qw3", "most")),
        "scores_differ_draft": of("draft", lambda r: not same(r, "wv3", "qw3")),
        "scores_differ_qwen": of("qw3", lambda r: not same(r, "wv3", "qw3")),
        "scores_differ_whisper": of("wv3", lambda r: not same(r, "wv3", "qw3")),
        "against_the_draft": {
            "two_other_passes": against("others"), "three_other_passes": against("others", lambda r: r["votes"] == 3),
            "score_whisper": against("wv3"), "score_qwen": against("qw3"), "both_scores": against("qw3", lambda r: same(r, "wv3", "qw3")),
            "two_other_passes_and_both_scores": against("others", lambda r: same(r, "wv3", "qw3", "others")),
            **{f"only_{n}": against("theirs", lambda r, n=n: r["alone"] == n) for n in ("pk3", "wv3", "qw3")}},
    }


def recordings(folders, names, each):
    jobs, minutes = [(f, n) for f in folders for n in names], sum(len(read_wav(f)) for f in folders) / SR / 60
    errors = Counter()
    for (_, n), k in zip(jobs, each(word_errors, *zip(*jobs, strict=True)), strict=True):
        errors[n] += k
    return {"recordings": len(folders), "minutes": round(minutes, 1), "words": sum(len(written(f, said(f))) for f in folders),
            "errors": dict(errors), "all_four_agree": dict(sum(each(agreed, folders), Counter())), "list": the_list(folders, minutes, each)}


def main():
    with ProcessPoolExecutor(6) as pool:
        out = measure(pool.map)
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8")
    print(json.dumps(out, indent=1))


def measure(each):
    folders = calls()
    table = {}
    for folder in folders:
        ref = tokens(text_of(said(folder)))
        table[folder.name] = {"words": len(ref), "said": [""] + [x for w in ref for x in (w, "")],
                              "names": set(tokens(" ".join(proper_names(folder)))),
                              **{n: cells(ref, tokens(text_of(heard(folder, n)))) for n in (*CANDIDATES, NAMED, CROWDED)}}
    words = sum(c["words"] for c in table.values())
    listed = json.loads((HERE / "calls.json").read_text(encoding="utf8"))
    minutes = sum(c["to"] - c["from"] for c in listed if c["call"] in table) / 60
    out = {"calls": len(folders), "minutes": round(minutes, 1), "words": words,
           "corrected": recordings(corrected(), (*FOUR, LONG), each), "danish": recordings(danish(), DANISH, each),
           "models": {}, "times": {}, "sets": {}, "list": the_list(folders, minutes, each),
           "in_common": {f"{a}+{b}": in_common(a, b, table) for a, b in itertools.combinations(CANDIDATES, 2)}}
    for n, repo in CANDIDATES.items():
        per = {k: errors((n,), c)["draft"] for k, c in table.items()}
        out["models"][n] = {"model": repo, "errors": sum(per.values()),
                            "seconds": round(sum(json.loads((f / f"pass_{n}.json").read_text(encoding="utf8"))["secs"] for f in folders))}
        off = np.array([x for f in folders for x in clock(f, n)])
        out["times"][n] = {"median": round(float(np.median(off)), 3), "within_0.3": round(float(np.mean(off <= 0.3)), 3)}
    best = sorted(CANDIDATES, key=lambda n: out["models"][n]["errors"])
    named = {g: label for label, g in SETS.items()}
    groups = [*SETS.values(), *(g for g in itertools.combinations(best, 4) if not any(set(g) == set(s) for s in SETS.values()))]
    jobs, found, per_call = [(f, g) for g in groups for f in folders], defaultdict(Counter), {}
    for (_, group), n in zip(jobs, each(counted, *zip(*jobs, strict=True)), strict=True):
        found[group] += n
    for group in groups:
        per_call[group] = {k: errors(group, c) for k, c in table.items()}
        row = sum(per_call[group].values(), Counter())
        out["sets"]["+".join(group)] = {"label": named.get(group, ""), **{k: row[k] for k in ("draft", "shared", "unlisted")},
                                        **{f"{k}_a_minute": round(found[group][k] / minutes, 1) for k in ("two", "all")}}
    ours = per_call[SETS["the four passes"]]
    for label, group in SETS.items():
        diff = {k: [per_call[group][c][k] - ours[c][k] for c in table] for k in ("draft", "shared", "unlisted")}
        out["sets"]["+".join(group)]["calls_where_ours_is"] = {k: {"better": sum(d > 0 for d in v), "worse": sum(d < 0 for d in v)}
                                                                for k, v in diff.items()} if label != "the four passes" else {}
    out["names"] = {"places": sum(w in c["names"] for c in table.values() for w in c["said"][1::2]),
                    "right": {n: names_right(n, table) for n in (*CANDIDATES, NAMED, CROWDED)},
                    "errors_in_all_words": {n: sum(errors((n,), c)["draft"] for c in table.values()) for n in ("qw3", NAMED, CROWDED)},
                    "strangers": sum(len(strangers(f)) for f in folders), "strangers_written": sum(map(strangers_written, folders))}
    items = [j for f in folders if (f / "disputes.json").exists() for j in json.loads((f / "disputes.json").read_text(encoding="utf8"))]
    if items:
        out["disputes"] = settled(items)
    return out


if __name__ == "__main__":
    main()
