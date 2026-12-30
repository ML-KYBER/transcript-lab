import csv
import json
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from fetch import SOUND, TEXT, download, to_wav

from transcript_lab.passes import read_wav, require_mlx
from transcript_lab.speakers import find, label

HERE = Path(__file__).resolve().parent
WHOLE = HERE / "work" / "whole"
CALLS = {
    "used_to_choose_the_setting": ["4462231", "4474506", "4479741", "4480850", "4482311", "4483733"],
    "fresh": ["4469836", "4474229", "4479944", "4481552", "4483296", "4483857"],
}


def fetch(call):
    folder = WHOLE / call
    if (folder / "audio16k.wav").exists():
        return
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        download(TEXT.format(call), folder / "said.nlp")
        download(SOUND.format(call), Path(tmp, "sound.mp3"))
        to_wav(Path(tmp, "sound.mp3"), folder)


def said(folder):
    with open(folder / "said.nlp", encoding="utf8") as f:
        rows = [r for r in csv.DictReader(f, delimiter="|", quoting=csv.QUOTE_NONE) if r["ts"] and r["endTs"]]
    return [{"raw": r["token"] + r["punctuation"], "s": float(r["ts"]), "e": float(r["endTs"]), "who": r["speaker"]} for r in rows]


def right(ws, voices):
    spoke, told = defaultdict(list), defaultdict(Counter)
    for w, v in zip(ws, voices, strict=True):
        spoke[w["who"]].append(w["s"])
        told[w["who"]][v] += 1
    n, taken = 0, defaultdict(list)
    for who in sorted(told, key=lambda x: -len(spoke[x])):
        a, b = min(spoke[who]), max(spoke[who])
        for v, words in told[who].most_common():
            if all(min(b, d) - max(a, c) < 20 for c, d in taken[v]):
                taken[v].append((a, b))
                n += words
                break
    return n


def measure(ws, audio):
    _, *heard = find(ws, audio)
    voices = label(ws, *heard)[-1]
    n = right(ws, voices)
    return {"words": len(ws), "right": n, "share": round(n / len(ws), 4), "voices": len(set(voices)),
            "speakers_in_the_text": len({w["who"] for w in ws}), "minutes": round(len(audio) / 16000 / 60, 1)}


def main():
    require_mlx()
    out = {}
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, sum(CALLS.values(), [])))
    for part, calls in CALLS.items():
        out[part] = []
        for call in calls:
            out[part].append(measure(said(WHOLE / call), read_wav(WHOLE / call)))
            print(part, call, out[part][-1], flush=True)
        out[f"{part}_mean"] = round(float(np.mean([c["share"] for c in out[part]])), 4)
    (HERE / "speakers.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
