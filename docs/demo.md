# The demo

A whole job on a recording made for it, from the four models to the Word file, with an answer key to score the result against.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/walkthrough.png">
  <img src="films/walkthrough.webp" alt="A silent film of the whole job: four models write the call down, the page of tlab edit goes from one doubtful place to the next, a silence hides a syllable, and then the check and the Word file." width="800">
</picture>

The same film [as a video](films/walkthrough.mp4). To settle the call yourself, [open it in your browser](https://ml-kyber.github.io/transcript-lab/lab/edit.html). [A second page](https://ml-kyber.github.io/transcript-lab/lab/index.html) shows the finished job: what each model heard, who speaks, and the faults that were planted.

## What is there

| Folder | What |
|---|---|
| `demo/call/` | what a real job starts with: the recording, the platform's transcript and the company's fact sheet |
| `demo/job/` | the job: the work folder, the final text, the Word file, the wordings that were scored, the note to the reader, the log of every command, and what the operator found unclear in the manual |
| `demo/key/` | the answer key: what was said and by whom, the clean transcript, and the errors planted in the platform's transcript |
| `demo/make/` | the scripts that made the call and the platform's transcript |
| `demo/score.py`, `demo/results.json` | the scoring, and its result |

## The call

Lumavik is an invented maker of heat pumps. Three of its people present the third quarter of 2026 from a room, and two analysts ask questions over the phone. The voices come from a speech model. The room, the phone line, the noise and the noise gate are added by a script.

The script plants what makes real calls hard: fillers, restarts, corrected slips, invented names, figures that sound alike, a question spoken over the end of an answer, one-word interjections, and a noise gate that cuts one syllable.

The platform's transcript was written for the demo, with the faults such transcripts can have. It holds 18 planted errors, listed in `demo/key/platform-errors.json`. It is not the output of any real platform.

## Who did the job

The operator was a language model, not a person. It had the recording, the platform's transcript, the fact sheet and the manual: [the steps](steps.md), [the house style](house-style.md) and [the gotchas](gotchas.md), with every example that came from the demo call replaced. It did not have the script, the answer key or the source code, and it could not listen. It worked from what the tool prints.

This is the third run on this call. The two before it were done with versions 1.0 and 1.2 of the tool, and what their operators found unclear went into the manual. So the manual knew more this time. The operator was not told about the earlier runs.

`demo/job/` holds what the operator handed in.

The feedback then changed the tool, so what the tool writes by itself was made again with version 1.3: `asr.txt`, the draft, the worksheet, `regions.json`, the check of the platform's transcript, the Word file and the subtitles. The four models wrote the same words again. What the operator wrote is untouched. That is why the log counts 21 marks where the worksheet now has 19, and 7.5% wrong words in the platform's transcript where the check now says 6.4%.

## The job

**Transcribe.** 72 seconds of model time for a call of just over six minutes. The tool took the names from the fact sheet and found the five voices by itself.

**The worksheet.** The draft with 19 marks in it. Four of them:

```
[2 name, 00:31.4: Lumavic. | Lumovic. (pk3) | Lumavik. (wv3, qw3)]
[8 silence, 02:49.5: no sound at all for 0.8 s]
[11 word, 04:00.8: And | year. And (pk3) | quarter. And (wv3)]
[13 another voice, 04:11.7 to 04:12.3: Speaker 4]
```

The fact sheet settles the names. Most of the others are a matter of reading the sentence.

**A dispute the scores do not settle.** Helena Brandt is about to say when an order will be booked, and Tom Okafor starts to speak over the end of her sentence. Was it the "fourth quarter", the "fourth year" or just "the fourth"? The operator scored the whole exchange. Closer to zero is better:

| The whole exchange | Whisper large-v3 | Qwen3-ASR 1.7B |
|---|---:|---:|
| "... in the fourth quarter. And is that, sorry, is that at group margin?" | -6.71 | -13.05 |
| "... in the fourth. And is that, sorry, is that at group margin?" | -12.88 | -10.37 |
| "... in the fourth year. And is that, sorry, is that at group margin?" | -16.61 | -19.82 |

Both models put "year" last. For the rest they disagree. So the operator looked at the sound: her voice goes on after "fourth", at a pitch that is not his. Three of the four models write "quarter" when they hear only this clip, and the sentence needs the word. The operator kept it and flagged the place in [the note to the reader](../demo/job/note.md).

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/dispute-dark.png">
  <source media="(max-width: 700px)" srcset="images/dispute-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/dispute-wide-dark.png">
  <img src="images/dispute-wide-light.png" alt="Log-likelihoods for two clips and two models, Whisper and Qwen. Fourth quarter is closer to zero than fourth year every time. Qwen puts the sentence without either word closest." width="1000">
</picture>

**A place the audio cannot settle.** All four models hear "so the margin guidance is changed". The sentence before it says that the margin range "stays where it was". The worksheet has a mark there: no sound at all for 0.8 seconds. `tlab acoustics` shows the rest. Her voice comes back at full level, on the vowel, without the "ch". The start of the word is gone.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/gate-dark.png">
  <source media="(max-width: 700px)" srcset="images/gate-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/gate-wide-dark.png">
  <img src="images/gate-wide-light.png" alt="Waveform with 0.74 seconds of digital silence before the word changed." width="1000">
</picture>

The operator wrote "unchanged", from the sentence before and the fact sheet, and flagged it as something the recording cannot prove.

**The check.** `tlab verify` lists 11 places, and each has a reason: "unchanged", the names from the fact sheet, "$" for "dollars", "quarter", and two slips the speakers corrected themselves, "14, sorry" and "is that, sorry".

**The platform's transcript.** `tlab compare --platform` finds at least 55 wrong words in it, among them the backlog, the growth and the margin, a lost "not", a sentence nobody said, two missing remarks and names that cover two voices. Of the 18 planted errors it shows 17. The one it cannot show is the cut syllable.

**The files.** The Word file has 23 turns, with the times taken from the models. The [subtitles](../demo/job/subtitles.srt) and a [page with the sound](https://ml-kyber.github.io/transcript-lab/demo/job/final.html) come from the same text.

<img src="images/before-after.png" alt="Two document pages side by side: the platform transcript, and the finished transcript with the names and speakers corrected." width="1000">

The first page of each, as Quick Look on macOS shows them. Word uses the fonts of the template, Arial in the built-in one.

## How it came out

Against the clean transcript in the answer key, 851 words:

| Text | Word errors | Rate |
|---|---:|---:|
| Platform transcript | 70 | 8.2% |
| Cohere Transcribe 2.0 | 19 | 2.2% |
| Parakeet v3 | 22 | 2.6% |
| Whisper large-v3 | 27 | 3.2% |
| Qwen3-ASR 1.7B | 15 | 1.8% |
| Finished transcript | 0 | 0.0% |

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/errors-dark.png">
  <source media="(max-width: 700px)" srcset="images/errors-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/errors-wide-dark.png">
  <img src="images/errors-wide-light.png" alt="Bar chart of word error rates: the four models 1.8 to 3.2%, the finished transcript 0.0% and, set apart, the platform transcript 8.2%." width="1000">
</picture>

The models write fillers and restarts, which the clean transcript leaves out, so part of their errors here are not mishearings. Against the 858 words as spoken they make 12, 17, 22 and 8.

Words under the right speaker: 64.3% in the platform's transcript, 99.8% as the tool found the voices by itself, 100.0% in the finished text. The tool had two words wrong. One is "quarter", which the draft does not have. The other is "Understood." at the start of an analyst's turn, and the worksheet has a mark there: another voice.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/speakers-dark.png">
  <source media="(max-width: 700px)" srcset="images/speakers-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/speakers-wide-dark.png">
  <img src="images/speakers-wide-light.png" alt="Three timelines of the call with a lane for each of the five speakers: the answer key, what the tool found, with one short stretch wrong, and the platform transcript, with more than two minutes under the wrong name." width="1000">
</picture>

Fifteen checks on the planted faults:

| Check | Platform | Cohere Transcribe 2.0 | Parakeet v3 | Whisper large-v3 | Qwen3-ASR 1.7B | Finished |
|---|---|---|---|---|---|---|
| The syllable the noise gate cut: "unchanged" | no | no | no | no | no | yes |
| Nine names spelled as the company spells them, at every mention | 0 of 9 | 3 of 9 | 4 of 9 | 6 of 9 | 9 of 9 | 9 of 9 |
| A restart dropped: "and we saw growth" | yes | no | yes | no | no | yes |
| A self-correction kept: "a margin of 15%" | no | no | no | no | no | yes |
| A filler that sounds like a word: "The third quarter", not "Our" | yes | yes | yes | no | yes | yes |
| Notation: Q1 '27 | no | no | no | no | no | yes |
| Notation: USD 30 million | yes | yes | yes | yes | yes | yes |
| Notation: $32 million | yes | no | no | yes | no | yes |
| Two figures: 1.24 billion, a little under 12% | no | yes | yes | yes | yes | yes |
| A small word that carries the meaning: "do not see a risk" | no | yes | yes | yes | yes | yes |
| No sentence that nobody said | no | yes | yes | yes | yes | yes |
| No words after the call has ended | yes | yes | yes | yes | yes | yes |
| The question spoken over an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |
| "Okay." inside an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |
| "Right." inside an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |

A model has no speakers, so the last three do not apply to it.

What still differs from the key: 24 words in punctuation or capitals, and 32 paragraphs where the key has 30. The scoring ignores both.

## A real call

The same operator also finished 15 minutes of a call that nobody made for a test: an earnings call from [a public set](https://huggingface.co/datasets/ArtificialAnalysis/Earnings22-Cleaned-AA) whose text was corrected by hand. The speakers are on the phone, and there was no material with it. The operator spelled the names from what it knew, as somebody would who looks up the company's website. The corrected text keeps every word, repeats and slips included, so the operator did too.

| Text of the real call | Word errors | Rate |
|---|---:|---:|
| Cohere Transcribe 2.0, the draft | 77 | 4.5% |
| Parakeet v3 | 146 | 8.5% |
| Whisper large-v3 | 210 | 12.2% |
| Qwen3-ASR 1.7B | 64 | 3.7% |
| Finished text | 38 | 2.2% |

The operator put 49 of the draft's errors right and made 10 new ones. That leaves half of them, far from the zero of the demo call:

- For 19 of the 38 none of the four models has the words of the corrected text. An operator who cannot listen has little to go by there.
- The corrected text has mistakes of its own, and they count as errors here. In one sentence its figure does not fit the percentage beside it, and all four models heard the figure that does.
- Many of the others are small words and the ends of words: "this" or "these", "the question" or "questions".

Only the counts are published, in [`bench/finished.json`](../bench/finished.json).

## What it does not show

- The demo call is synthetic, short and clean. A real one has worse lines, more people talking at once and voices the models have a harder time with.
- It is one call, and three runs by operators of the same kind.
- The platform's errors were chosen, not found. Its numbers say what was planted.
- The planted faults and the manual come from the same maker. A real call brings faults nobody thought of.

## What the three runs changed

All three operators wrote down what the manual got wrong, and the manual and the tool changed. After the first:

- `tlab compare` never listed the places where only the platform differs, so an invented sentence and a lost "not" went unlisted. `tlab compare --platform` now lists them.
- The manual said that the higher score wins. It now says to look at the clip first, because a score cannot judge a sound that is missing.
- The manual now tells you how to tell a cut from a pause, and what the hiss of a phone line proves.

After the second:

- Qwen wrote all numbers of one stretch in words, and nearly half of the list was nothing else. The tool now reads "four hundred and twelve" as 412.
- The operator had to print the whole call to look for a sound that is missing. The worksheet now has a mark at every such silence.
- The manual now says what to score when the word in doubt lies under the second voice, and what the lists leave out.

After the third, whose [feedback](../demo/job/manual-feedback.md) is stored with the job:

- Every mark on the worksheet has its time, because `tlab words`, `tlab acoustics` and `tlab score` all ask for one.
- A silence where another voice starts gets no mark any more. It is a pause, not a lost syllable.
- `tlab compare --platform` counted "9" against "the ninth of" as a wrong number. What is only written in another way is now listed apart and not counted.
- `tlab asr` prints the names it found in the material, so you see at once which one is missing.
- The manual now says that two scores that disagree cancel each other out, that a date in digits does not tell you how it was said, and how to see that a word has lost its first consonant.

The real call added more:

- Whisper wrote nothing for the first 28 seconds, and one mark covered all of them. A model that skipped a whole stretch now has no say there, and the worksheet tells you so.
- `tlab words` and `tlab acoustics` print the time the way every other command does, in minutes and seconds.
- The [house style](house-style.md#when-every-word-counts) has a part for texts that keep every word. The manual now says that a clip of a few words shows best what was really said, and that no score can tell whether a word was said twice.

## Make it again

The scoring, the figures and the data of the second page, from the stored job:

```
python demo/score.py
python tools/figures.py
python tools/build_lab_data.py
```

The recording needs kokoro-onnx, soundfile and scipy, and the files `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the kokoro-onnx release `model-files-v1.0`, in a folder of your choice:

```
python demo/make/make_call.py MODELS_DIR
python demo/make/make_platform.py
```

The noise uses fixed seeds. A call you make again is a new recording all the same, and needs a job of its own.
