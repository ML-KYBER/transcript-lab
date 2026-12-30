import json
from pathlib import Path

from measure import cells, wrong
from run import FOUR
from text import heard, said, text_of, tokens

from transcript_lab.passes import SR, read_final, read_wav

HERE = Path(__file__).resolve().parent
WORK = HERE / "work" / "finished"


def main():
    want = tokens(text_of(said(WORK)))
    lines = [""] + [x for w in want for x in (w, "")]
    texts = {n: text_of(heard(WORK, n)) for n in FOUR}
    texts["finished"] = " ".join(p for t in read_final(WORK / "final.txt") for p in t["paras"])
    missed = {n: [wrong(got, right) for got, right in zip(cells(want, tokens(t)), lines, strict=True)] for n, t in texts.items()}
    pairs = list(zip(missed[FOUR[0]], missed["finished"], strict=True))
    left = [(n, all(models)) for n, *models in zip(missed["finished"], *(missed[n] for n in FOUR), strict=True) if n]
    out = {"minutes": round(len(read_wav(WORK)) / SR / 60, 1), "words": len(want), "errors": {n: sum(v) for n, v in missed.items()},
           "put_right": sum(max(0, a - b) for a, b in pairs), "made": sum(max(0, b - a) for a, b in pairs),
           "left_where_no_model_is_right": sum(n for n, nobody in left if nobody)}
    (HERE / "finished.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
