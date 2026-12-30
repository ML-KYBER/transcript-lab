# The benchmark

This folder measures how good each speech model is, which four go best together, whether the list of doubtful places holds the mistakes, whether the speakers are right, and how many errors are left in a finished text. What came out is in [choosing the models](../docs/choosing-the-models.md). You do not need any of it to use the tool.

| Recordings | What they are for | From |
|---|---|---|
| 22 stretches of about three minutes, listed in `calls.json` | comparing the models and the sets of four, and the places where they disagree | [Earnings-22](https://github.com/revdotcom/speech-datasets/tree/main/earnings22) by Rev, CC BY-SA 4.0. Three calls were left out because their published word times do not fit the sound |
| six recordings of 15 to 22 minutes, their text corrected by hand | the real size of the errors, and what the list finds | [Earnings-22 cleaned](https://huggingface.co/datasets/ArtificialAnalysis/Earnings22-Cleaned-AA) by Artificial Analysis |
| the first 150 clips of the Danish test part, joined | Danish | [FLEURS](https://huggingface.co/datasets/google/fleurs) by Google, CC BY 4.0 |
| twelve whole calls | the speakers | Earnings-22 |

The repository holds only the numbers of the calls and the seconds used. The sound and the text are downloaded to `bench/work/`, which git ignores.

## Run it

It needs an Apple Silicon Mac, ffmpeg and about 20 GB for the models. From the top folder of a clone:

```
uv run --extra mlx python bench/fetch.py
uv run --extra mlx python bench/run.py
uv run --extra mlx python bench/disputes.py
uv run --extra mlx python bench/measure.py
uv run --extra mlx python bench/speakers.py
```

| Script | What it does |
|---|---|
| `fetch.py` | downloads the recordings, cuts out the stretches and keeps the published text with its times |
| `run.py` | transcribes them with the functions of `tlab asr`: the short stretches with the four models and three others, and with Qwen when it is given the names of the call and when a hundred names from other calls are mixed in. The long recordings with the four, and with Parakeet in long chunks. The Danish clips with Edda and the three others |
| `disputes.py` | collects the places where the passes disagree and one wording is what was said, and scores them with the functions of `tlab score` |
| `measure.py` | counts, prints and writes `results.json` |
| `speakers.py` | downloads the whole calls, finds the speakers with the functions of `tlab asr` and writes `speakers.json` |
| `finished.py` | counts the errors in a transcript that was finished from the worksheet, and writes `finished.json`. It reads `bench/work/finished/`: the work folder of one of the long recordings with its `final.txt`, and the corrected text `said.json` |

## How it counts

- **One spelling.** `text.py` writes both texts the same way before they are compared: numbers as digits, no punctuation, no fillers, British and American spelling alike.
- **Word errors.** Substitutions, missing words and extra words against the published text.
- **Shared errors.** For a set of four, the errors of the first pass at places where the three others have the same wrong words. No comparison can show those.
- **Fewer than two others differ.** The errors of the first pass at places where at most one other pass has other words.
- **What the list finds.** The errors of the draft where another pass has the right words, and how many of them have a mark on the spot or within two words of it. Two words, because two ways to line up the same texts can put an error on one side of a word or on the other, and whoever listens to a mark hears its neighbours too.
- **Errors in common.** The errors that two models make at the same place with the same wrong words.
- **Against the draft.** The disputes where a rule picks other words than the draft, and how often the rule and the draft are right there.
- **Names.** Words of the published text that are never written with a small letter in any of the calls, and that do not begin a sentence there.
- **Calls, not words.** The words of one call are not independent of each other, so for each comparison `results.json` also says in how many calls the one set is better and in how many the other.
- **Speakers.** Each number that the published text gives to a speaker is matched to the voice that has most of its words. One voice may stand for two numbers only if they do not speak in the same part of the call, because the published text often gives a person a new number later on.

The published text of the 22 stretches has small errors of its own, and the corrected text of the long recordings still has a few, so no model can reach zero there. Whisper picks its words at random where a stretch is hard to hear, so a run of your own can differ by a few words.
