# Data formats

One job has one work folder. Everything in it is made from your recording, so keep it as carefully as the recording itself (see [privacy](privacy.md)). Times are in seconds from the start of the recording unless a field says otherwise.

| File | Written by | What it is for |
|---|---|---|
| `draft.txt` | `asr`, `speakers` | the text of the first pass with its speakers, not checked |
| `worksheet.md` | `asr`, `speakers` | the same text with a mark at every doubtful place |
| `instructions.md` | `asr`, `speakers` | how to get from the worksheet to `final.txt`, for an AI |
| `final.txt` | you, your AI or `edit` | the finished text. Every command that checks or makes something reads it |
| `audio16k.wav` | `asr` | the recording, for every step that listens |
| `pass_NAME.json` | `asr` | one transcription each |
| `speakers.json`, `speaker_frames.npz` | `asr`, `speakers` | who said which word, and the voice scores behind it |
| `edit.json` | `edit` | what you have settled on the page, so that it opens where you stopped |
| `regions.json` | `compare` | every place where the passes differ |
| `platform-check.txt` | `compare --platform` | what is wrong in a platform's transcript |
| `scores_NAME.json` | `score` | the scores of a jobs file |
| `subtitles.txt`, `.srt`, `.vtt` | `srt` | the subtitles, and their text with one line each |
| `.docx`, `.html` | `docx`, `page` | the Word file and the page to read along |

## audio16k.wav

The recording as one channel, 16 kHz, 16-bit PCM. `tlab asr` makes it again on every run. Give each recording a folder of its own, so passes of two recordings never mix.

## pass_NAME.json

`NAME` is `co2`, `pk3`, `wv3` or `qw3`, and for Danish `wv3`, `ed2`, `pk3` or `qw3`. The first one there, in this order, is the first pass: the draft, the speakers and the comparison are built on its words.

| Field | Content |
|---|---|
| `name` | the pass name |
| `model` | the model repository it ran |
| `lang` | the language code given to `asr` |
| `prompt` | the names from `--material` and `--prompt`, for the two models that take them, else `null` |
| `secs` | how long the pass took, model loading included |
| `words` | list of `{w, s, e, p}`: word as written, start, end, confidence from 0 to 1 |
| `sents` | list of `{s, e, text}`: sentences, or for Whisper its segments |

`p` is the probability of the word's weakest token, and for Whisper that of the word. The times of `qw3` are borrowed from the other passes, see [how it works](how-it-works.md).

```json
{"w": "Good", "s": 1.12, "e": 1.44, "p": 0.997}
```

## draft.txt

The words of the first pass under the speakers that were found, one sentence per line. It has the form of `final.txt`, so you can start correcting right away. Nothing in it has been checked. Every run of `asr` or `speakers` writes it again, and never touches `final.txt`.

## worksheet.md

The draft with a mark at every doubtful place, and at the top a list of the marks by kind.

```
[12 number, 31:07.4: 30 | 13 (pk3, wv3) | nothing (qw3)]
[13 silence, 31:09.2: no sound at all for 0.4 s]
[14 another voice, 31:31.4 to 31:32.0: Speaker 2]
```

A mark holds its number, its kind, its time, the words of the draft, and what the other passes heard with their names. The kinds are number, not, name, silence, another voice, word and small word. A pass that heard the same as the draft is not in the mark.

## speakers.json

| Field | Content |
|---|---|
| `speakers` | the names. "Speaker 1" speaks first, or the names you gave with `--speaker` |
| `ref` | the pass whose words are labelled |
| `marked` | true if the voices were learnt from stretches you gave |
| `turns` | list of `{sp, s, e, i0, i1}`: speaker, start, end, first and last index into `words`, both included |
| `words` | list of `{w, s, e, raw_sp, sp, margin, f0}` |

In `words`, `raw_sp` is the label of the voice alone and `sp` the label after smoothing. A word too short for a voice label carries the smoothed one in both. `margin` is the lead of the best voice over the second, 99 with a single speaker and 0 where there is too little sound. `f0` is the pitch in Hz, or `null`.

## speaker_frames.npz

A NumPy archive with 100 frames for every second of audio.

| Array | Content |
|---|---|
| `L` | speakers by frames: how strongly each voice is heard. The log-odds that it is speaking, or with `--speaker` the log-likelihood under its voice model |
| `voiced` | frames: true where somebody speaks |
| `f0` | frames: pitch in Hz, NaN where there is none. Only measured with `--speaker` |
| `names` | the speaker names, in the order of the rows of `L` |

## regions.json

`{ref, regions}`: the first pass and every place where another pass differs, including those that are not listed. It is rewritten on each run of `compare`, and only a run with `--all` adds the places where the platform stands alone.

| Field of a region | Content |
|---|---|
| `t`, `e` | start and end in the first pass |
| `kind` | number, not, name, word or small word |
| `listed` | true if it is printed and gets a mark in the worksheet |
| `differ` | the passes whose words are not those of the first. Two ways of writing the same words count as one, such as a number in words and in digits. `pl` is only counted with `--all` |
| `ref` | the words of the first pass, normalised |
| `pre`, `post` | four words before and after |
| `pk3`, `wv3`, `qw3` | what each other pass has there, normalised, empty for nothing, and null where that pass alone left out a whole stretch. With another `--ref`, the keys change accordingly |
| `pl` | the platform's wording, only with `--platform` |
| `draft`, `said` | the same as written, in whole words: the first pass, and a map with the others |
| `i0`, `i1` | first word in the first pass, and the one after the last |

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
| `free` | map from pass name to what that model writes when it hears only the clip. A Parakeet text may end in `[low: ...]`, its doubtful tokens. Empty with `--no-free` |
| `scores` | map from `wv3` and `qw3` to a list of `[log-likelihood, candidate]`, best first |

## final.txt

The finished text, as plain text in UTF-8. You write it, or your AI does, or `tlab edit` while you work on the page.

```
# Ingrid Dahl
Good morning, everyone, and welcome.

A second paragraph of the same turn.

# Marcus Lindqvist
Thank you, Ingrid.
```

A line that starts with `# ` opens a turn and names the speaker. A blank line ends a paragraph. Lines without a blank line between them join into one paragraph. Text before the first `# ` line stops the command, and so does a `#` without a space after it.

When `tlab edit` finds that somebody else changed the file since it last saved, it keeps that version as `final-before.txt`. It does the same with a Word file, a page or subtitles that you changed yourself after it made them.

## The files at the end

`tlab docx` writes a `.docx`: the heading, then per turn a bold line `Name (mm:ss-mm:ss)` and its paragraphs. Times past an hour are written `h:mm:ss`.

`tlab srt` writes `subtitles.srt` and `subtitles.vtt`, and `subtitles.txt` with one line per subtitle and ` | ` where a subtitle breaks into two lines. You can give that file back, changed with `--split` or translated with `--translation`.

`tlab page` writes one `.html` with the text, the time of every word and the sound inside.
