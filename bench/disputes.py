import json
import shutil
import tempfile
import time

import numpy as np
from run import CANDIDATES, FOUR
from text import bare, calls, heard, said, text_of, tokens

from transcript_lab.passes import SR, read_wav, require_mlx
from transcript_lab.places import find_places
from transcript_lab.score import qwen_pass, whisper_pass

BEFORE, AFTER, LONGEST = 7, 5, 8


def fits(want, part):
    return any(want[i:i + len(part)] == part for i in range(len(want) - len(part) + 1))


def places(folder, group=FOUR):
    with tempfile.TemporaryDirectory() as tmp:
        for name in group:
            shutil.copy(folder / f"pass_{name}.json", tmp)
        return find_places(tmp, group[0])[2]


def disputes(folder):
    words, want, out = heard(folder, FOUR[0]), tokens(text_of(said(folder))), []
    for p in places(folder):
        a, b = max(0, p["i0"] - BEFORE), min(len(words), p["i1"] + AFTER)
        before, after = text_of(words[a:p["i0"]]), text_of(words[p["i1"]:b])
        wordings, heard_by = {}, {}
        for n in (FOUR[0], *p["said"]):
            text = p["draft"] if n == FOUR[0] else p["said"][n]
            key = " ".join(tokens(text))
            wordings.setdefault(key, " ".join([before, *map(bare, text.split()), after]).strip())
            heard_by.setdefault(key, []).append(n)
        right = [k for k in wordings if fits(want, tokens(before)[-3:] + k.split() + tokens(after)[:3])]
        start, end = max(0, words[a]["s"] - 0.1), words[b - 1]["e"] + 0.15
        if len(wordings) > 1 and len(right) == 1 and max(len(k.split()) for k in wordings) <= LONGEST and end - start < 30:
            out.append({"id": f"{folder.name}-{p['i0']}-{p['i1']}", "start": round(start, 2), "end": round(end, 2),
                        "prompt": text_of(words[max(0, a - 25):a]), "candidates": list(wordings.values()),
                        "heard_by": list(heard_by.values()), "right": wordings[right[0]], "listed": p["listed"], "scores": {}})
    return out


def main():
    require_mlx()
    folders = calls()
    jobs, sound, at = {f: disputes(f) for f in folders}, [], 0
    for f, items in jobs.items():
        sound.append(read_wav(f))
        for j in items:
            j.update(start=j["start"] + at, end=j["end"] + at)
        at += len(sound[-1]) / SR
    everything, audio = sum(jobs.values(), []), np.concatenate(sound)
    print(f"{len(everything)} disputes where one wording is what was said", flush=True)
    for name, judge in (("wv3", whisper_pass), ("wtu", whisper_pass), ("qw3", qwen_pass)):
        t0, res = time.time(), {j["id"]: {"free": {}, "scores": {}} for j in everything}
        judge(CANDIDATES[name], audio, everything, "en", res, False)
        for j in everything:
            [j["scores"][name]] = res[j["id"]]["scores"].values()
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)
    for folder, items in jobs.items():
        (folder / "disputes.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
