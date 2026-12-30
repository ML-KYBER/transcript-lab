import re

from .passes import align, given_words, load_all, names, plain, spoken

LONE = {"pk3", "qw3"}
HOLE = 12
IMPORTANT = ["number", "not", "name", "silence", "another voice", "word", "small word"]
NOT = {"not", "no", "never", "nor", "without", "cannot", "none", "ikke", "ej", "aldrig", "ingen", "intet", "uden", "nej"}
SMALL = set("a an the of to in on at for and or but so that this these those it its is are was were be been i we you they he she our "
            "your their as with by from do does did have has had will would can could there here just very also then than what which who "
            "when where how all some any up out about into over yeah yes okay well like know mean kind sort really actually "
            "en et den det de der som at og i på til af for med er var har havde vil kan skal vi jeg du han hun os jer dem sig så også "
            "men om fra ved når hvis eller jo da nu her ja altså bare lige meget mere man min vores".split())


def bound(ops, x, side):
    c = []
    for tag, i1, i2, j1, j2 in ops:
        if not (i1 <= x <= i2):
            continue
        if tag == "equal":
            c.append(j1 + (x - i1))
        elif x == i1:
            c.append(j1)
        elif x == i2:
            c.append(j2)
        else:
            c.append(j1 if side == "s" else j2)
    return min(c) if side == "s" else max(c)


def holes(ops):
    found = {n: [(i1, i2) for tag, i1, i2, j1, j2 in oc if tag != "equal" and i2 - i1 >= max(HOLE, 4 * (j2 - j1))]
             for n, oc in ops.items() if n != "pl"}
    if len(found) < 2:
        return {}
    return {n: [(a, b) for a, b in own if not any(a < d and c < b for m in found if m != n for c, d in found[m])]
            for n, own in found.items()}


def skipped(work):
    P = load_all(work)
    ref = P.pop(names(work)[0])
    found = holes({n: align(ref, words) for n, words in P.items()})
    return [(n, ref[a]["s"], ref[b - 1]["e"]) for n, own in found.items() for a, b in own]


def present(voters, gone, s, e):
    return [n for n in voters if not any(a < max(e, s + 1) and s < b for a, b in gone.get(n, []))]


def disputed(ops, voters, size):
    mark = [set() for _ in range(size + 1)]
    for n in voters:
        for tag, i1, i2, _, _ in ops[n]:
            if tag != "equal":
                for k in range(i1, max(i2, i1 + 1)):
                    mark[min(k, size)].add(n)
    regions, k = [], 0
    while k <= size:
        if mark[k]:
            s = k
            while k <= size and mark[k]:
                k += 1
            regions.append((s, min(k, size)))
        else:
            k += 1
    return regions


def text_at(tokens, a, b):
    return " ".join(t["n"] for t in tokens[a:b])


def written(tokens, a, b):
    return " ".join({t["k"]: t["raw"] for t in tokens[a:b]}.values())


def whole(tokens, a, b):
    while b > a and 0 < a and tokens[a - 1]["k"] == tokens[a]["k"]:
        a -= 1
    while b > a and b < len(tokens) and tokens[b]["k"] == tokens[b - 1]["k"]:
        b += 1
    return a, b


def differing(ref, passes, voters):
    ops = {n: align(ref, words) for n, words in passes.items()}
    gone = holes(ops)
    heeded = {n: [op for op in oc if op[1:3] not in gone.get(n, [])] for n, oc in ops.items()}
    for s, e in disputed(heeded, voters, len(ref)):
        mine, heard, differ = heard_at(ref, passes, ops, present(voters, gone, s, e), s, e)
        if differ:
            yield s, e, mine, heard, differ


def heard_at(ref, passes, ops, voters, s, e):
    mine = text_at(ref, s, e)
    heard = {n: text_at(passes[n], bound(oc, s, "s"), len(passes[n]) if e == len(ref) else bound(oc, e, "e")) for n, oc in ops.items()}
    return mine, heard, [n for n in voters if spoken(heard[n]) != spoken(mine)]


def whole_words(ref, passes, ops, s, e):
    back = {n: [(tag, j1, j2, i1, i2) for tag, i1, i2, j1, j2 in oc] for n, oc in ops.items()}
    a, b = whole(ref, s, e)
    while True:
        at = {n: whole(passes[n], bound(oc, a, "s"), len(passes[n]) if b == len(ref) else bound(oc, b, "e")) for n, oc in ops.items()}
        wide = whole(ref, min([a, *(bound(back[n], c, "s") for n, (c, _) in at.items())]),
                     max([b, *(bound(back[n], d, "e") for n, (_, d) in at.items())]))
        if wide == (a, b):
            return a, b, at
        a, b = wide


def is_name(text, starts):
    for word in text.split():
        bare = word.strip(".,;:?!\"'()[]")
        plain = bare[1:].islower() or len(bare) < 2
        if any(c.isupper() for c in bare) and bare.split("'")[0] not in ("I", "A", "OK", "Okay") and not (starts and plain):
            return True
        starts = bool(re.search(r"[.?!]\W*$", word))
    return False


def kind_of(mine, heard, said, starts, given):
    words = set().union(*(set(plain(text).split()) ^ set(plain(mine).split()) for text in heard)) - {"1"}
    if any(c.isdigit() for w in words for c in w):
        return "number"
    if words & NOT:
        return "not"
    if words & given or any(is_name(text, starts) for text in said):
        return "name"
    return "small word" if words <= SMALL else "word"


def raw_span(tokens, a, b):
    start = tokens[a]["k"] if a < len(tokens) else tokens[-1]["k"] + 1
    return start, tokens[b - 1]["k"] + 1 if b > a else start


def find_places(work, ref_name=None, platform=None, count_platform=False):
    P = load_all(work)
    ref_name = ref_name or names(work)[0]
    ref, given = P.pop(ref_name), given_words(work)
    if platform:
        P["pl"] = platform
    voters, spots = [n for n in P if count_platform or n != "pl"], []
    ops = {n: align(ref, words) for n, words in P.items()}
    gone = holes(ops)
    for s, e, *_, differ in differing(ref, P, voters):
        a, b, _ = whole_words(ref, {n: P[n] for n in differ}, {n: ops[n] for n in differ}, s, e)
        while spots and a < spots[-1][3]:
            s, _, a, _ = spots.pop()
        spots.append((s, e, a, b))
    return ref_name, ref, [place_at(ref, P, ops, voters, gone, given, ref_name, *spot) for spot in spots]


def in_doubt(draft, voters, differ):
    if "ed2" in voters:
        return "ed2" in differ
    return len(differ) > 1 or draft == "co2" and set(differ) <= LONE


def place_at(ref, P, ops, voters, gone, given, ref_name, s, e, a, b):
    there = present(P, gone, s, e)
    voters = [n for n in voters if n in there]
    mine, heard, differ = heard_at(ref, P, ops, voters, s, e)
    a, b, at = whole_words(ref, {n: P[n] for n in there}, {n: ops[n] for n in there}, a, b)
    first, last = ref[min(s, len(ref) - 1)], ref[max(min(s, len(ref) - 1), e - 1)]
    draft, said, (i0, i1) = written(ref, a, b), {n: written(P[n], *span) for n, span in at.items()}, raw_span(ref, a, b)
    starts = a == 0 or bool(re.search(r"[.?!]\W*$", ref[a - 1]["raw"]))
    named = any(given & set(heard[n].split()) - set(mine.split()) for n in differ)
    return {"t": round(first["s"], 2), "e": round(last["e"], 2), "ref": mine, "pre": text_at(ref, max(0, s - 4), s),
            "post": text_at(ref, e, e + 4), **{n: text if n in there else None for n, text in heard.items()}, "differ": differ,
            "kind": kind_of(mine, [heard[n] for n in differ], [draft, *(said[n] for n in differ)], starts, given),
            "listed": named or in_doubt(ref_name, voters, differ), "draft": draft, "said": said, "i0": i0, "i1": i1}
