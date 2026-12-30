# The demo

A whole job on a recording made for it, from the four passes to the Word file, with an answer key to score the result against.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/walkthrough.png">
  <img src="films/walkthrough.webp" alt="A silent film of the whole job: four passes, who speaks, where the passes disagree, one dispute settled, one that the audio cannot settle, the check and the Word file." width="800">
</picture>

The same film [as a video](films/walkthrough.mp4). To move through the call yourself, open [the demo page](../lab/index.html) from a clone.

## What is there

| Folder | What |
|---|---|
| `demo/call/` | what a real job starts with: the recording, the platform's transcript and the company's fact sheet |
| `demo/job/` | the job: the work folder, the disputes, the final text, the Word file, the note to the reader and the log of every command |
| `demo/key/` | the answer key: what was said and by whom, the clean transcript, and the errors planted in the platform's transcript |
| `demo/make/` | the scripts that made the call and the platform's transcript |
| `demo/score.py`, `demo/results.json` | the scoring, and its result |

## The call

Lumavik is an invented maker of heat pumps. Three of its people present the third quarter of 2026 from a room, and two analysts ask questions over the phone. The voices come from a speech model. The room, the phone line, the noise and the noise gate are added by a script.

The script plants what makes real calls hard: fillers, restarts, corrected slips, invented names, figures that sound alike, a question spoken over the end of an answer, one-word interjections, and a noise gate that cuts one syllable.

The platform's transcript was written for the demo, with the faults such transcripts can have. It holds 18 planted errors, listed in `demo/key/platform-errors.json`. It is not the output of any real platform.

## Who did the job

The operator was a language model, not a person. It had the recording, the platform's transcript, the fact sheet and the manual: [the steps](steps.md), [the house style](house-style.md) and [the gotchas](gotchas.md), with every example that came from the demo call replaced. It did not have the script, the answer key or the source code.

This is the second run on this call. The first was done on 29 December 2026 with the four passes of version 1.0, and what its operator found unclear went into the manual. So the manual knew more this time, for instance how to tell a cut from a pause. The second operator was not told about the first run. Both ended without a word error.

`demo/job/` holds what the second operator handed in, unchanged but for one file. `regions.json` was made again afterwards, because `tlab compare` and `tlab verify` have since learnt to read numbers in words. So the log counts 15 places shown of 51, where it is now 12 of 29. The queue that the log and the feedback mention belonged to the set-up of the run. The tool has none.

## The job

**Four passes.** 73 seconds of model time for a call of just over six minutes. The names from the fact sheet went in with `--prompt`.

**Who speaks.** The operator ran `tlab speakers` with one safe stretch per person, then again with more of them. From the end of the last run:

```
short stretches where another voice dominates inside a turn (check these):
  Tom Okafor inside Marcus Lindqvist: 03:36.8-03:36.9 (0.2 s) | Okay.
  Sara Whitfield inside Marcus Lindqvist: 03:36.8-03:36.9 (0.2 s) | Okay.
  Tom Okafor inside Helena Brandt: 04:32.9-04:33.3 (0.4 s) | Perfect.
  ...
```

A caller says "Okay." in the middle of an answer, and the voice models hardly know which caller. The hiss of the phone line shows that it was one of the two. The operator gave it to Tom Okafor, because the answer is to his question.

**Where the passes disagree.** 29 places. `tlab compare` prints 12 of them: those where at least two passes differ from the first, and those where a single pass has a name from the list. Four of the twelve:

```
00:31.4 [pk3+wv3+qw3] ...a strong one for [lumavic] revenue grew 14 percent...  -> pk3/pl: lumovic | wv3/qw3: lumavik
01:20.6 [wv3+qw3] ...expand the plant in [olborg] the new line adds...  -> wv3/qw3: aalborg | pl: alborg
04:00.8 [pk3+wv3+qw3] ...it in the fourth [and is that] sorry is that at...  -> pk3: year is that | wv3: quarter and is that | qw3/pl: quarter
04:38.5 [qw3] ...next question comes from [sarah] whitfield at colder finch...  -> qw3: sara
```

**A dispute the scores half settle.** Helena Brandt is about to say when an order will be booked, and Tom Okafor starts to speak over the end of her sentence. Was it the "fourth quarter", the "fourth year" or just "the fourth"? The operator scored a clip that ends as he starts. Closer to zero is better:

| Up to the second voice | Whisper large-v3 | Qwen3-ASR 1.7B |
|---|---:|---:|
| "... book it in the fourth quarter." | -5.63 | -18.75 |
| "... book it in the fourth." | -10.02 | -15.71 |
| "... book it in the fourth year." | -9.03 | -25.00 |

Both models put "quarter" before "year", and they do so again in a longer clip with both voices. That rules out "year". Whether she got the word out at all is less sure: Qwen likes the sentence better without it. In the longer clip three of the four models write "quarter" by themselves. The operator kept the word and flagged the place in [the note to the reader](../demo/job/note.md).

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/dispute-dark.png">
  <source media="(max-width: 700px)" srcset="images/dispute-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/dispute-wide-dark.png">
  <img src="images/dispute-wide-light.png" alt="Log-likelihoods for two clips and two models, Whisper and Qwen. Fourth quarter is closer to zero than fourth year every time." width="1000">
</picture>

**A dispute the audio cannot settle.** All four passes hear "so the margin guidance is changed", and every score agrees. The sentence before it says that the margin range "stays where it was". `tlab acoustics` shows why the models are wrong: the level reads 0 for 0.74 seconds, and then the word starts at full level.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/gate-dark.png">
  <source media="(max-width: 700px)" srcset="images/gate-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/gate-wide-dark.png">
  <img src="images/gate-wide-light.png" alt="Waveform with 0.74 seconds of digital silence before the word changed, and scores where both models rate changed above unchanged." width="1000">
</picture>

The operator noticed the place while reading. It wrote "unchanged" from the sentence before and the fact sheet, and flagged it as something the recording cannot prove. Then it printed the whole call with `tlab acoustics` to look for a second gap of that kind. There is none.

**The check.** `tlab verify` lists ten places, and each has a reason: "unchanged" against "changed", names from the fact sheet, the notations "Q1 '27" and "$", a stutter and the corrected slip "14, sorry".

**The Word file.** 23 turns, with the times taken from the passes.

<img src="images/before-after.png" alt="Two document pages side by side: the platform transcript, and the finished transcript with the names and speakers corrected." width="1000">

The first page of each, as Quick Look on macOS shows them. Word uses the fonts of the template, Arial in the built-in one.

## How it came out

Against the clean transcript in the answer key, 851 words:

| Text | Word errors | Rate |
|---|---:|---:|
| Platform transcript | 70 | 8.2% |
| Cohere Transcribe 2.0 | 19 | 2.2% |
| Parakeet v3 | 23 | 2.7% |
| Whisper large-v3 | 24 | 2.8% |
| Qwen3-ASR 1.7B | 12 | 1.4% |
| Finished transcript | 0 | 0.0% |

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/errors-dark.png">
  <source media="(max-width: 700px)" srcset="images/errors-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/errors-wide-dark.png">
  <img src="images/errors-wide-light.png" alt="Bar chart of word error rates: the four passes 1.4 to 2.8%, the finished transcript 0.0% and, set apart, the platform transcript 8.2%." width="1000">
</picture>

The passes write fillers and restarts, which the clean transcript leaves out, so part of their errors here are not mishearings. Against the 858 words as spoken they make 12, 17, 21 and 10.

Words under the right speaker: 64.3% in the platform's transcript, 99.3% in the first run of the voice models, 100.0% in the finished one. That first run learnt the voices from 123 of the call's 368 seconds. Of the 581 words outside those stretches, 99.0% are right. The six that are not are three short remarks inside somebody else's answer, and "quarter", which the first pass does not have.

Fifteen checks on the planted faults:

| Check | Platform | Cohere Transcribe 2.0 | Parakeet v3 | Whisper large-v3 | Qwen3-ASR 1.7B | Finished |
|---|---|---|---|---|---|---|
| The syllable the noise gate cut: "unchanged" | no | no | no | no | no | yes |
| Nine names spelled as the company spells them, at every mention | 0 of 9 | 3 of 9 | 2 of 9 | 7 of 9 | 9 of 9 | 9 of 9 |
| A restart dropped: "and we saw growth" | yes | no | no | yes | no | yes |
| A self-correction kept: "a margin of 15%" | no | no | no | no | no | yes |
| A filler that sounds like a word: "The third quarter", not "Our" | yes | yes | yes | no | yes | yes |
| Notation: Q1 '27 | no | no | no | no | no | yes |
| Notation: USD 30 million | yes | yes | no | yes | no | yes |
| Notation: $32 million | yes | no | no | yes | no | yes |
| Two figures: 1.24 billion, a little under 12% | no | yes | yes | yes | yes | yes |
| A small word that carries the meaning: "do not see a risk" | no | yes | yes | yes | yes | yes |
| No sentence that nobody said | no | yes | yes | yes | yes | yes |
| No words after the call has ended | yes | yes | yes | yes | yes | yes |
| The question spoken over an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |
| "Okay." inside an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |
| "Right." inside an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |

A pass has no speakers, so the last three do not apply to it.

What still differs from the key: 25 words in punctuation or capitals, and 38 paragraphs where the key has 30. The scoring ignores both.

## What it does not show

- The call is synthetic, short and clean. A real one has worse lines, more people talking at once and voices the models have a harder time with.
- It is one call, and two runs by operators of the same kind.
- The platform's errors were chosen, not found. Its numbers say what was planted.
- The planted faults and the manual come from the same maker. A real call brings faults nobody thought of.

## What the two runs changed

Both operators wrote down what the manual got wrong, and the manual and the tool changed. After the first:

- `tlab compare` never listed the places where only the platform differs, so an invented sentence and a lost "not" went unlisted. With `--all` it lists them now, 23 on this call.
- The manual said that the higher score wins. It now says to look at the clip first, because a score cannot judge a sound that is missing.
- The manual now tells you to run `tlab speakers` twice, how to tell a cut from a pause, and what the hiss of a phone line proves.

After the second, whose [feedback](../demo/job/manual-feedback.md) is stored with the job:

- Qwen wrote all numbers of one stretch in words. 22 of the 51 places in the list were nothing else, so `tlab compare` and `tlab verify` now read "four hundred and twelve" as 412.
- The manual now says how to search a whole call for a sound that is missing, which no comparison can show.
- It also says what to score when the word in doubt lies under the second voice, and what the lists of `tlab compare` and `tlab verify` leave out.

While the demo page was built, one more fault showed up: `tlab compare` lost words that a pass adds after the last word of the reference. That is fixed as well.

## Make it again

The scoring and the demo page's data, from the stored job:

```
python demo/score.py
python tools/build_lab_data.py
```

The recording needs kokoro-onnx, soundfile and scipy, and the files `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the kokoro-onnx release `model-files-v1.0`, in a folder of your choice:

```
python demo/make/make_call.py MODELS_DIR
python demo/make/make_platform.py
```

The noise uses fixed seeds. A call you make again is a new recording all the same, and needs its own passes.
