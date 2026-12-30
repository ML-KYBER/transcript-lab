# The benchmark

This folder measures which four speech models go best together, on stretches of real earnings calls. What came out is in [choosing the models](../docs/choosing-the-models.md). You do not need any of it to use the tool.

The calls are from [Earnings-22](https://github.com/revdotcom/speech-datasets/tree/main/earnings22), published by Rev under CC BY-SA 4.0. The repository holds only the numbers of the calls and the seconds used, in `calls.json`. The sound and the text are downloaded to `bench/work/`, which git ignores. Three calls were left out because their published word times do not fit the sound.

## Run it

It needs an Apple Silicon Mac, ffmpeg and about 16 GB for the models. From the top folder of a clone:

```
uv run --extra mlx python bench/fetch.py
uv run --extra mlx python bench/run.py
uv run --extra mlx python bench/disputes.py
uv run --extra mlx python bench/measure.py
```

| Script | What it does |
|---|---|
| `fetch.py` | downloads each call, cuts out the stretch and keeps the published text with its times |
| `run.py` | transcribes every stretch with the four models and three others, with the functions of `tlab asr`, and once more with Qwen when it is given the names |
| `disputes.py` | collects the places where the passes disagree and one wording is what was said, and scores them with the functions of `tlab score` |
| `measure.py` | counts, prints and writes `results.json` |

## How it counts

- **One spelling.** `text.py` writes both texts the same way before they are compared: numbers as digits, no punctuation, no fillers, British and American spelling alike.
- **Word errors.** Substitutions, missing words and extra words against the published text.
- **Shared errors.** For a set of four, the errors of the first pass at places where the three others have the same wrong words. No comparison can show those.
- **Errors outside the list.** The errors of the first pass at places where fewer than two other passes differ. `tlab compare` only shows those with `--all`.
- **Errors in common.** The errors that two models make at the same place with the same wrong words.
- **Names.** Words of the published text that are never written with a small letter in any of the calls, and that do not begin a sentence there. In the pass `qw3-named` Qwen is given the names of the call, as `--prompt` does in a job.
- **Calls, not words.** The words of one call are not independent of each other, so for each comparison `results.json` also says in how many calls the one set is better and in how many the other.

The published text has small errors of its own, so no model can reach zero. Whisper picks its words at random where a stretch is hard to hear, so a run of your own can differ by a few words.
