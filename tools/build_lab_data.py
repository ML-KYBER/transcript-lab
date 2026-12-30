import argparse
import difflib
import html
import json
import re
import zipfile
from pathlib import Path

import numpy as np

from transcript_lab.edit import ASSETS, Job
from transcript_lab.passes import SR, align, load_all, names, norm, platform_words, read_final, read_wav, spoken
from transcript_lab.places import bound, differing

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"
WORK = DEMO / "job" / "work"
REPO = "https://github.com/ML-KYBER/transcript-lab"
PEAK_HOP = SR // 20
SILENT_SAMPLES = SR * 60 // 1000
VOICE_STEP = 10
VOICE_SMOOTH = 31
LABEL = re.compile(r"^(.+?)\s*\((\d\d:\d\d(?::\d\d)?)\s*-\s*(\d\d:\d\d(?::\d\d)?)\)$")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def r2(x):
    return round(float(x), 2)


def seconds(clock):
    total = 0
    for part in clock.split(":"):
        total = total * 60 + int(part)
    return total


def peaks(y):
    return [round(float(np.abs(y[i:i + PEAK_HOP]).max()), 3) for i in range(0, len(y), PEAK_HOP)]


def silence(y):
    edges = np.flatnonzero(np.diff(np.r_[0, (y == 0).astype(np.int8), 0]))
    return [[r2(a / SR), r2(b / SR)] for a, b in zip(edges[::2], edges[1::2], strict=True) if b - a >= SILENT_SAMPLES]


def voice_track():
    z = np.load(WORK / "speaker_frames.npz")
    voiced, scores = z["voiced"], z["L"]
    kernel = np.ones(VOICE_SMOOTH) / VOICE_SMOOTH
    smooth = np.vstack([np.convolve(row, kernel, mode="same") for row in scores])
    lead, margin = [], []
    for i in range(0, smooth.shape[1], VOICE_STEP):
        cell = smooth[:, i:i + VOICE_STEP].mean(axis=1)
        order = np.argsort(cell)[::-1]
        heard = voiced[i:i + VOICE_STEP].mean() >= 0.5
        lead.append(int(order[0]) if heard else -1)
        margin.append(round(float(cell[order[0]] - cell[order[1]]), 1) if heard else 0)
    return {"lead": lead, "margin": margin, "names": [str(n) for n in z["names"]]}


def pass_words(loaded, ref_name):
    order = names(WORK)
    ref = loaded[ref_name]
    flagged = {n: set() for n in order}
    for name in order:
        if name == ref_name:
            continue
        for _, i1, i2, j1, j2 in align(ref, loaded[name]):
            mine, theirs = (spoken(" ".join(w["n"] for w in part)) for part in (ref[i1:i2], loaded[name][j1:j2]))
            if mine != theirs:
                flagged[ref_name].update(range(i1, i2))
                flagged[name].update(range(j1, j2))
    out = []
    for name in order:
        data = load_json(WORK / f"pass_{name}.json")
        words, at = [], 0
        for w in data["words"]:
            size = len(norm(w["w"]))
            item = {"w": w["w"].strip(), "s": r2(w["s"]), "e": r2(w["e"]), "p": r2(w["p"])}
            if any(at + k in flagged[name] for k in range(size)):
                item["d"] = 1
            at += size
            words.append(item)
        out.append({"name": name, "model": data["model"], "words": words})
    return out


def final_turns(loaded):
    turns = read_final(DEMO / "job" / "final.txt")
    tokens, owner, shown, out = [], [], [], []
    for turn in turns:
        paras = []
        for para in turn["paras"]:
            words = []
            for word in para.split():
                item = {"w": word}
                for n in norm(word):
                    tokens.append(n)
                    owner.append(len(shown))
                words.append(item)
                shown.append(item)
            paras.append(words)
        out.append({"sp": turn["sp"], "paras": paras})
    times = {}
    for words in loaded.values():
        sm = difflib.SequenceMatcher(a=tokens, b=[w["n"] for w in words], autojunk=False)
        for i, j, size in sm.get_matching_blocks():
            for d in range(size):
                times.setdefault(i + d, words[j + d])
    spans = {}
    for i, t in times.items():
        s, e = spans.get(owner[i], (t["s"], t["e"]))
        spans[owner[i]] = (min(s, t["s"]), max(e, t["e"]))
    known = sorted(spans)
    mids = [np.interp(k, known, [spans[x][0] for x in known]) for k in range(len(shown))]
    last = 0.0
    for k, item in enumerate(shown):
        s, e = spans.get(k, (mids[k], mids[k]))
        last = max(last, float(s))
        item["s"] = r2(last)
        item["e"] = r2(max(float(e), last))
    for turn in out:
        turn["s"] = turn["paras"][0][0]["s"]
        turn["e"] = turn["paras"][-1][-1]["e"]
    return out, [{"n": n} for n in tokens], [shown[i]["w"] for i in owner]


def shown_text(tokens):
    words, previous = [], None
    for word in tokens:
        if word != previous:
            words.append(word)
        previous = word
    return " ".join(words)


def around(opcodes, shown_by_token, s, e, reach=4):
    size = opcodes[-1][2]
    a, b = bound(opcodes, s, "s"), bound(opcodes, e, "e")
    before, after = bound(opcodes, max(0, s - reach), "s"), bound(opcodes, min(size, e + reach), "e")
    return {"final": shown_text(shown_by_token[a:b]), "final_pre": shown_text(shown_by_token[before:a]),
            "final_post": shown_text(shown_by_token[b:after])}


def notes():
    lines = (DEMO / "job" / "note.md").read_text(encoding="utf8").splitlines()
    found = [(re.match(r"(?:- )?(?:\*\*)?(\d\d:\d\d), ", line), line) for line in lines]
    return [(seconds(m[1]), line.removeprefix("- ").replace("**", "")) for m, line in found if m]


def overruled(opcodes, shown_by_token, ref, first, last):
    for tag, i1, i2, _, _ in opcodes:
        if tag != "equal" and first <= i1 < i2 <= last:
            said = around(opcodes, shown_by_token, i1, i2)["final"].strip(".,;:?!")
            return {"pre": " ".join(w["n"] for w in ref[max(0, i1 - 4):i1]), "heard": " ".join(w["n"] for w in ref[i1:i2]),
                    "final": said, "post": " ".join(w["n"] for w in ref[i2:i2 + 4])}
    return None


def regions(loaded, ref_name, final_tokens, shown_by_token, jobs):
    stored = load_json(WORK / "regions.json")["regions"]
    ref = loaded[ref_name]
    others = {n: w for n, w in loaded.items() if n != ref_name}
    ranges = [(s, e) for s, e, *_ in differing(ref, others, list(others))]
    if len(ranges) != len(stored):
        raise SystemExit("regions.json does not match the passes: run tlab compare again")
    to_final = align(ref, final_tokens)
    out = []
    for index, (region, (s, e)) in enumerate(zip(stored, ranges, strict=True)):
        item = dict(region)
        start = ref[min(s, len(ref) - 1)]["s"]
        end = ref[e - 1]["e"] if e > s else start
        item.update({"id": f"r{index}", "t": r2(region["t"]), "s": r2(start), "e": r2(max(end, start)), "jobs": [],
                     **around(to_final, shown_by_token, s, e)})
        out.append(item)
    loose = []
    for job in jobs:
        sets = [set(norm(c)) for c in job["candidates"]]
        contested = set().union(*sets) - set.intersection(*sets)
        numbers = [c for c in contested if len(c) > 1 and c.isdigit()]
        taken = False
        for item in out:
            said = " ".join(item.get(n) or "" for n in ["ref", *others]).split()
            if job["span"][0] <= item["t"] < job["span"][1] + 0.2 and (contested & set(said) or any(c in w for c in numbers for w in said)):
                item["jobs"].append(job["id"])
                taken = True
        if not taken:
            loose.append(job)
    groups = []
    for job in sorted(loose, key=lambda j: j["span"]):
        s, e = job["span"]
        if groups and s < groups[-1]["e"]:
            groups[-1]["e"] = max(groups[-1]["e"], e)
            groups[-1]["jobs"].append(job["id"])
        else:
            groups.append({"s": s, "e": e, "jobs": [job["id"]]})
    for group in groups:
        s, e = group["s"], group["e"]
        inside = [w for w in ref if s <= w["s"] < e]
        first = ref.index(inside[0]) if inside else 0
        last = first + len(inside)
        out.append({"id": f"j-{group['jobs'][0]}", "t": r2(s), "s": r2(s), "e": r2(e), "differ": [], "jobs": group["jobs"], "agreed": True,
                    "ref": " ".join(w["n"] for w in inside), "pre": "", "post": "",
                    "overruled": overruled(to_final, shown_by_token, ref, first, last), **around(to_final, shown_by_token, first, last)})
    written = notes()
    for item in out:
        item["note"] = [text for t, text in written if item["s"] - 1 <= t + 0.99 and t <= item["e"] + 0.5]
    span = {job["id"]: job["span"] for job in jobs}
    for item in out:
        item["jobs"].sort(key=lambda i: (span[i][0], -span[i][1]))
    return sorted(out, key=lambda x: (x["t"], x["id"]))


def heard_only(text):
    return " ".join(text.split(" [low:")[0].split())


def scored_jobs():
    out = []
    listed = [(job, path.stem) for path in sorted(DEMO.glob("job/jobs*.json")) for job in load_json(path)]
    for job, stem in listed:
        result = load_json(WORK / f"scores_{stem}.json").get(job["id"])
        if not result:
            continue
        table = [{"text": c, "logp": {}} for c in job["candidates"]]
        for model, rows in result["scores"].items():
            lookup = {text: value for value, text in rows}
            for row in table:
                if row["text"] in lookup:
                    row["logp"][model] = r2(lookup[row["text"]])
        out.append({"id": job["id"], "span": [r2(v) for v in result["span"]], "prompt": job.get("prompt", ""),
                    "candidates": [row["text"] for row in table], "table": table,
                    "free": {name: heard_only(text) for name, text in result["free"].items()}})
    return out


def platform_paragraphs(path):
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf8")
    turns = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        text = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))).strip()
        if not text or re.search(r'<w:pStyle w:val="[^"]*(Heading|Overskrift|Title)', p):
            continue
        label = LABEL.match(text) if "<w:b/>" in p else None
        if label:
            turns.append({"sp": label[1], "s": seconds(label[2]), "e": seconds(label[3]), "paras": [], "label_marks": []})
        elif turns:
            turns[-1]["paras"].append({"text": text, "marks": []})
    return turns


def find_all(turns, fragment):
    pattern = re.compile(r"(?<!\w)" + re.escape(fragment) + r"(?!\w)", re.I)
    hits = []
    for t, turn in enumerate(turns):
        hits += [(t, -1, m.start(), m.end()) for m in pattern.finditer(turn["sp"])]
        for p, para in enumerate(turn["paras"]):
            hits += [(t, p, m.start(), m.end()) for m in pattern.finditer(para["text"])]
    return hits


def at_break(turns, hit):
    t, p, a, b = hit
    return p >= 0 and (a == 0 or b == len(turns[t]["paras"][p]["text"]))


def add_mark(turns, hit, mark):
    t, p, a, b = hit
    target = turns[t]["label_marks"] if p < 0 else turns[t]["paras"][p]["marks"]
    if any(a < other["b"] and b > other["a"] for other in target):
        return False
    target.append({"a": a, "b": b, **mark})
    target.sort(key=lambda m: m["a"])
    return True


def token_places(turns):
    places = []
    for t, turn in enumerate(turns):
        for p, para in enumerate(turn["paras"]):
            for m in re.finditer(r"\S+", para["text"]):
                places += [{"n": n, "t": t, "p": p, "a": m.start(), "b": m.end()} for n in norm(m[0])]
    return places


def speaker_runs(places, opcodes, truth):
    votes = {}
    for tag, i1, i2, j1, _ in opcodes:
        if tag == "equal":
            for d in range(i2 - i1):
                turn = places[i1 + d]["t"]
                who = truth[j1 + d]["name"]
                votes.setdefault(turn, {}).setdefault(who, 0)
                votes[turn][who] += 1
    return {t: max(v, key=v.get) for t, v in votes.items()}


def last_name(name):
    return name.split()[0].lower() if name else ""


def has_speaker_mark(turn, errors):
    marks = turn["label_marks"] + [m for para in turn["paras"] for m in para["marks"]]
    return any(errors[int(m["err"][1:])]["kind"] == "speaker" for m in marks)


def time_marks(turns, ref, lines):
    places = token_places(turns)
    opcodes = align(places, ref)

    def span(first, last):
        a, b = bound(opcodes, first, "s"), bound(opcodes, last, "e")
        a = min(a, len(ref) - 1)
        return r2(ref[a]["s"]), r2(ref[max(a, b - 1)]["e"])

    for t, turn in enumerate(turns):
        own = [k for k, tok in enumerate(places) if tok["t"] == t]
        for mark in turn["label_marks"]:
            start = span(own[0], own[0] + 1)[0]
            mark["s"], mark["e"] = start, r2(min(start + 6, span(own[-1], own[-1] + 1)[1]))
        for p, para in enumerate(turn["paras"]):
            for mark in para["marks"]:
                if mark.get("missing"):
                    line = next(x for x in lines if mark["said"] == f"{x['name']}: {x['spoken']}")
                    mark["s"], mark["e"] = r2(line["start"]), r2(line["end"])
                    continue
                hit = [k for k in own if places[k]["p"] == p and places[k]["a"] < mark["b"] and places[k]["b"] > mark["a"]]
                mark["s"], mark["e"] = span(hit[0], hit[-1] + 1)


def place_errors(turns, errors, lines):
    truth = [{"n": n, "name": line["name"], "line": i} for i, line in enumerate(lines) for n in norm(line["spoken"])]
    places = token_places(turns)
    opcodes = align(places, truth)
    speakers = speaker_runs(places, opcodes, truth)
    to_platform = {}
    for tag, i1, i2, j1, _ in opcodes:
        if tag == "equal":
            for d in range(i2 - i1):
                to_platform[j1 + d] = i1 + d
    out = []
    for number, err in enumerate(errors):
        entry = dict(err, id=f"p{number}", placed=False)
        platform, real = err["platform"], err["truth"]
        mark = {"err": entry["id"]}
        pieces = []
        separator = ";" if ";" in platform else ","
        left = [x.strip() for x in platform.split(separator)]
        right = [x.strip() for x in real.split(separator)]
        if err["kind"] in ("name", "notation") and len(left) == len(right):
            pieces = list(zip(left, right, strict=True))
        elif "/" in platform:
            pieces = [(x.strip(" ."), real) for x in platform.split("/")]
        else:
            quoted = re.search(r"'(.+)'", platform)
            stripped = re.sub(r"^[^:]{1,40}:\s+", "", platform)
            pieces = [(quoted[1] if quoted else stripped, real)]
        for fragment, said in pieces:
            for hit in find_all(turns, fragment):
                if err["kind"] == "paragraph" and not at_break(turns, hit):
                    continue
                entry["placed"] |= add_mark(turns, hit, dict(mark, said=said))
        if not entry["placed"] and platform == "(nothing)":
            said = real.split(":", 1)[-1].strip()
            for i, line in enumerate(lines):
                if norm(line["spoken"]) != norm(said) or not real.startswith(line["name"]):
                    continue
                before = [k for k, tok in enumerate(truth) if tok["line"] < i and k in to_platform]
                if before:
                    place = places[to_platform[before[-1]]]
                    hit = (place["t"], place["p"], place["b"], place["b"])
                    entry["placed"] |= add_mark(turns, hit, dict(mark, said=real, missing=True))
                    break
        if not entry["placed"] and err["kind"] == "speaker":
            for t, turn in enumerate(turns):
                if has_speaker_mark(turn, errors):
                    continue
                who = speakers.get(t)
                if who and last_name(who) != last_name(turn["sp"]) and who in real and last_name(turn["sp"]) in platform.lower():
                    entry["placed"] |= add_mark(turns, (t, -1, 0, len(turn["sp"])), dict(mark, said=who))
                    break
        out.append(entry)
    return out


def build():
    timeline = load_json(DEMO / "key" / "timeline.json")
    speakers = load_json(WORK / "speakers.json")
    loaded = load_all(WORK)
    ref_name = load_json(WORK / "regions.json")["ref"]
    y = read_wav(WORK)
    voice = voice_track()
    jobs = scored_jobs()
    final, final_tokens, shown_by_token = final_turns(loaded)
    docx = DEMO / "call" / "platform-transcript.docx"
    platform = platform_paragraphs(docx)
    errors = place_errors(platform, load_json(DEMO / "key" / "platform-errors.json"), timeline["lines"])
    time_marks(platform, loaded[ref_name], timeline["lines"])
    cast = {person["name"]: person for person in timeline["cast"].values()}
    for turn in platform:
        turn["who"] = difflib.get_close_matches(turn["sp"], cast, n=1, cutoff=0.5)[0]
    lines = []
    for line in timeline["lines"]:
        item = {"s": r2(line["start"]), "e": r2(line["end"]), "name": line["name"]}
        if line.get("trap"):
            item.update({"trap": line["trap"], "spoken": line["spoken"], "clean": line["clean"]})
        lines.append(item)
    results = load_json(DEMO / "results.json")
    people = results["speakers"]["found"]["people"]
    voice["names"] = [people[n] for n in voice["names"]]
    data = {
        "meta": {"title": timeline["title"], "duration": r2(timeline["duration"]), "repo": REPO, "ref": ref_name,
                 "speakers": [{"name": n, "role": cast.get(n, {}).get("role", ""), "line": cast.get(n, {}).get("line", "")}
                              for n in map(people.get, speakers["speakers"])],
                 "platform_words": len(platform_words(docx))},
        "peaks": peaks(y),
        "silence": silence(y),
        "voice": voice,
        "passes": pass_words(loaded, ref_name),
        "regions": regions(loaded, ref_name, final_tokens, shown_by_token, jobs),
        "scores": {job["id"]: {k: job[k] for k in ("span", "prompt", "table", "free")} for job in jobs},
        "turns": [{"sp": people[t["sp"]], "s": r2(t["s"]), "e": r2(t["e"])} for t in speakers["turns"]],
        "final": final,
        "platform": {"turns": platform, "errors": errors},
        "key": {"lines": lines, "gate": [[r2(a), r2(b)] for a, b in timeline.get("planted_gate", [])]},
        "results": results,
    }
    return "window.LAB = " + json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + ";\n"


def edit_page():
    page = Path(ASSETS, "edit.html").read_text(encoding="utf8")
    for old, new in (('"edit.css"', '"../src/transcript_lab/assets/edit.css"'), ('"edit.js"', '"../src/transcript_lab/assets/edit.js"'),
                     ("<title>Transcript Lab</title>", "<title>Transcript Lab: a demo call to settle</title>")):
        if page.count(old) != 1:
            raise SystemExit(f"edit.html has no {old}")
        page = page.replace(old, new)
    return page


def edit_data():
    data = Job(str(WORK)).data()
    data.update(title="Lumavik Q3 2026", file="final.txt", state=None,
                demo={"sound": "../demo/call/lumavik-q3-2026.mp3", "home": f"{REPO}#use-it-on-your-own-recording"})
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn the demo job into the two pages in lab/: data.js for index.html, and edit.html with "
                                 "data.json, the page of tlab edit with the demo call in it.")
    ap.add_argument("--out", type=Path, default=ROOT / "lab", help="the folder to write to, default lab")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    for name, text in (("data.js", build()), ("edit.html", edit_page()), ("data.json", edit_data())):
        (a.out / name).write_text(text, encoding="utf8", newline="\n")
        print(f"{name}: {len(text.encode('utf8')) / 1000:.0f} kB")


if __name__ == "__main__":
    main()
