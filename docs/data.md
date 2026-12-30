# Data formats

One job has one work folder. Everything in it is made from your recording, so keep it as carefully as the recording itself (see [privacy](privacy.md)). Times are in seconds from the start of the recording unless a field says otherwise.

| File | Written by | Read by |
|---|---|---|
| `audio16k.wav` | `asr` | `speakers`, `score`, `acoustics` |
| `pass_NAME.json` | `asr` | `speakers`, `compare`, `words`, `verify`, `docx` |
| `draft.txt` | `asr` | you |
| `speakers.json` | `speakers` | `words --speakers` |
| `speaker_frames.npz` | `speakers` | `acoustics` |
| `regions.json` | `compare` | you |
| a jobs file, any name | you | `score` |
| `scores_NAME.json` | `score` | you |
| `final.txt` | you | `verify`, `docx` |

## audio16k.wav

The recording as one channel, 16 kHz, 16-bit PCM. `tlab asr` makes it again on every run. Give each recording a folder of its own, so passes of two recordings never mix.

## pass_NAME.json

`NAME` is `co2`, `pk3`, `wv3` or `qw3`.

| Field | Content |
|---|---|
| `name` | the pass name |
| `model` | the model repository it ran |
| `lang` | the language code given to `asr` |
| `prompt` | the names and terms from `--prompt`, for the two models that take them, else `null` |
| `secs` | how long the pass took, model loading included |
| `words` | list of `{w, s, e, p}`: word as written, start, end, confidence from 0 to 1 |
| `sents` | list of `{s, e, text}`: sentences, or for Whisper its segments |

`p` is the probability of the word's weakest token, and for Whisper that of the word. The times of `qw3` are borrowed from the other passes, see [how it works](how-it-works.md).

```json
{"w": "Good", "s": 1.12, "e": 1.44, "p": 0.997}
```

## draft.txt

The sentences of the first pass, one per line, under one `# Speaker` line. It has the form of `final.txt`, so you can start correcting right away. Nothing in it has been checked, and every run of `asr` writes it again.

## speakers.json

| Field | Content |
|---|---|
| `speakers` | the names, in the order you gave them |
| `ref` | the pass whose words are labelled |
| `turns` | list of `{sp, s, e, i0, i1}`: speaker, start, end, first and last index into `words`, both included |
| `words` | list of `{w, s, e, raw_sp, sp, margin, f0}` |

In `words`, `raw_sp` is the label of the voice model alone and `sp` the label after smoothing. A word too short for a voice label carries the smoothed one in both. `margin` is the lead of the best voice over the second, 99 with a single speaker and 0 where there is too little sound. `f0` is the pitch in Hz, or `null`.

## speaker_frames.npz

A NumPy archive with 100 frames for every second of audio.

| Array | Content |
|---|---|
| `L` | speakers by frames: log-likelihood of each frame under each voice model |
| `voiced` | frames: true where the level is above the threshold |
| `f0` | frames: pitch in Hz, NaN where there is none or with `--no-pitch` |
| `names` | the speaker names, in the order of the rows of `L` |

## regions.json

`{ref, regions}`: the reference pass and every region of disagreement, including those not printed. It is rewritten on each run of `compare`, and only a run with `--all` adds the places where the platform stands alone.

| Field of a region | Content |
|---|---|
| `t` | time of the region in the reference pass |
| `ref` | the reference's words, normalised |
| `pre`, `post` | four reference words before and after |
| `pk3`, `wv3`, `qw3` | what each other pass has there, empty for nothing. With another `--ref`, the keys change accordingly |
| `pl` | the platform's wording, only with `--platform` |
| `differ` | the passes whose words are not the reference's. A number in words counts as the same number in digits. `pl` is only counted with `--all` |

## The jobs file

A JSON list you write for `tlab score`.

```json
[
  {"id": "order-booking", "span": "03:55.0-04:00.8", "prompt": "Helena, will you take that?",
   "candidates": ["Sure. The contract value is about 32 million dollars, and we expect to book it in the fourth quarter.",
                  "Sure. The contract value is about 32 million dollars, and we expect to book it in the fourth year."]}
]
```

| Field | Content |
|---|---|
| `id` | your name for the dispute, unique in the file |
| `span` | `mm:ss.s-mm:ss.s`, `h:mm:ss-h:mm:ss` or plain seconds `start-end`, 30 seconds at most. Instead of `span` you may give the numbers `start` and `end` |
| `prompt` | optional: what was said just before the clip |
| `candidates` | optional: the wordings to score |

## scores_NAME.json

`NAME` is the name of the jobs file without its extension, so `jobs.json` gives `scores_jobs.json`. It is a map from each `id` to:

| Field | Content |
|---|---|
| `span` | `[start, end]` |
| `free` | map from pass name to the free transcription of the clip. A Parakeet text may end in `[low: ...]`, its doubtful tokens. Empty with `--no-free` |
| `scores` | map from `wv3` and `qw3` to a list of `[log-likelihood, candidate]`, best first |

## final.txt

Plain text in UTF-8 that you write.

```
# Ingrid Dahl
Good morning, everyone, and welcome.

A second paragraph of the same turn.

# Marcus Lindqvist
Thank you, Ingrid.
```

A line that starts with `# ` opens a turn and names the speaker. A blank line ends a paragraph. Lines without a blank line between them join into one paragraph. Text before the first `# ` line stops the command, and so does a `#` without a space after it.

## The Word file

`tlab docx` writes a `.docx`: the heading, then per turn a bold line `Name (mm:ss-mm:ss)` and its paragraphs. Times past an hour are written `h:mm:ss`.
