import contextlib
import io
import itertools
import json
import runpy
import shutil
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from run import CANDIDATES, NAMED
from text import calls, heard, proper_names, said, text_of, tokens

from transcript_lab import compare
from transcript_lab.passes import ORDER, align, norm

HERE = Path(__file__).resolve().parent
edits = runpy.run_path(str(HERE.parent / "demo" / "score.py"))["edits"]
SETS = {
    "the four passes": tuple(ORDER),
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


def places(group, folder):
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        for name in group:
            shutil.copy(folder / f"pass_{name}.json", tmp)
        compare.main([tmp, "--ref", group[0]])
        regions = json.loads(Path(tmp, "regions.json").read_text(encoding="utf8"))["regions"]
    return Counter(all=len(regions), listed=sum(len(r["differ"]) > 1 for r in regions))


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
        rows.append({"lead": {n: a[0] - b[0] for n, (a, b) in ranked.items()}, "right": j["right"],
                     **{n: a[1] for n, (a, _) in ranked.items()},
                     "most": most[0][1] if len(most[0][0]) > len(most[1][0]) else None, "votes": len(most[0][0])})

    def of(choice, test=lambda r: True):
        return share(r[choice] == r["right"] for r in rows if test(r))

    def same(r, *names):
        return len({r[n] for n in names}) == 1

    def clear(r):
        return min(r["lead"]["wv3"], r["lead"]["qw3"]) >= 3

    return {
        "one_score": {n: {"all": of(n), "leads by less than 3": of(n, lambda r, n=n: r["lead"][n] < 3),
                          "leads by 3 to 6": of(n, lambda r, n=n: 3 <= r["lead"][n] < 6),
                          "leads by 6 or more": of(n, lambda r, n=n: r["lead"][n] >= 6)} for n in ("wv3", "wtu", "qw3")},
        "both_whispers_agree": of("wv3", lambda r: same(r, "wv3", "wtu")),
        "both_scores_agree": of("qw3", lambda r: same(r, "wv3", "qw3")),
        "both_scores_agree_by_3": of("qw3", lambda r: same(r, "wv3", "qw3") and clear(r)),
        "three_passes_against_one": of("most", lambda r: r["votes"] == 3),
        "most_passes_and_both_scores": of("qw3", lambda r: same(r, "wv3", "qw3", "most")),
        "most_passes_and_both_scores_by_3": of("qw3", lambda r: same(r, "wv3", "qw3", "most") and clear(r)),
        "both_scores_against_three_passes": of("qw3", lambda r: same(r, "wv3", "qw3") and r["votes"] == 3 and not same(r, "qw3", "most")),
        "scores_differ_qwen": of("qw3", lambda r: not same(r, "wv3", "qw3")),
        "scores_differ_whisper": of("wv3", lambda r: not same(r, "wv3", "qw3")),
    }


def main():
    folders = calls()
    table = {}
    for folder in folders:
        ref = tokens(text_of(said(folder)))
        table[folder.name] = {"words": len(ref), "said": [""] + [x for w in ref for x in (w, "")],
                              "names": set(tokens(" ".join(proper_names(folder)))),
                              **{n: cells(ref, tokens(text_of(heard(folder, n)))) for n in (*CANDIDATES, NAMED)}}
    words = sum(c["words"] for c in table.values())
    listed = json.loads((HERE / "calls.json").read_text(encoding="utf8"))
    minutes = sum(c["to"] - c["from"] for c in listed if c["call"] in table) / 60
    out = {"calls": len(folders), "minutes": round(minutes, 1), "words": words, "models": {}, "times": {}, "sets": {},
           "in_common": {f"{a}+{b}": in_common(a, b, table) for a, b in itertools.combinations(CANDIDATES, 2)}}
    for n, repo in CANDIDATES.items():
        per = {k: errors((n,), c)["draft"] for k, c in table.items()}
        out["models"][n] = {"model": repo, "errors": sum(per.values()),
                            "seconds": round(sum(json.loads((f / f"pass_{n}.json").read_text(encoding="utf8"))["secs"] for f in folders))}
        off = np.array([x for f in folders for x in clock(f, n)])
        out["times"][n] = {"median": round(float(np.median(off)), 3), "within_0.3": round(float(np.mean(off <= 0.3)), 3)}
    best = sorted(CANDIDATES, key=lambda n: out["models"][n]["errors"])
    named = {g: label for label, g in SETS.items()}
    per_call = {}
    for group in [*SETS.values(), *(g for g in itertools.combinations(best, 4) if not any(set(g) == set(s) for s in SETS.values()))]:
        per_call[group] = {k: errors(group, c) for k, c in table.items()}
        row, found = sum(per_call[group].values(), Counter()), sum((places(group, f) for f in folders), Counter())
        out["sets"]["+".join(group)] = {"label": named.get(group, ""), **{k: row[k] for k in ("draft", "shared", "unlisted")},
                                        **{f"{k}_a_minute": round(found[k] / minutes, 1) for k in ("listed", "all")}}
    ours = per_call[SETS["the four passes"]]
    for label, group in SETS.items():
        diff = {k: [per_call[group][c][k] - ours[c][k] for c in table] for k in ("draft", "shared", "unlisted")}
        out["sets"]["+".join(group)]["calls_where_ours_is"] = {k: {"better": sum(d > 0 for d in v), "worse": sum(d < 0 for d in v)}
                                                                for k, v in diff.items()} if label != "the four passes" else {}
    out["names"] = {"places": sum(w in c["names"] for c in table.values() for w in c["said"][1::2]),
                    "right": {n: names_right(n, table) for n in (*CANDIDATES, NAMED)},
                    "errors_in_all_words_with_the_names_given": sum(errors((NAMED,), c)["draft"] for c in table.values())}
    items = [j for f in folders if (f / "disputes.json").exists() for j in json.loads((f / "disputes.json").read_text(encoding="utf8"))]
    if items:
        out["disputes"] = settled(items)
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
