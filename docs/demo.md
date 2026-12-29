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

Its files stand as it left them, with three exceptions:

- One sentence that described the maker's computer is out of the log.
- `regions.json` and `final.docx` were built again with the same commands, after a fault in `tlab compare` and one in the title of the Word file were fixed.
- `speakers-first-run.json` was made again with the command in the log, because the second run had overwritten it.

The transcript itself was not touched after the scoring.

## The job

**Four passes.** 63 seconds of model time for a call of just over six minutes.

**Who speaks.** The operator ran `tlab speakers` with one safe stretch per person, then again with more of them. From the end of the last run:

```
short stretches where another voice dominates inside a turn (check these):
  Tom Okafor inside Marcus Lindqvist: 03:36.8-03:36.9 (0.2 s) | Okay.
  Sara Whitfield inside Marcus Lindqvist: 03:36.8-03:36.9 (0.2 s) | Okay.
  Tom Okafor inside Ingrid Dahl: 04:33.1-04:33.3 (0.2 s) | Perfect.
  ...
```

A caller says "Okay." in the middle of an answer. The voice models cannot tell which caller. The operator gave it to Tom Okafor, because the answer is to his question, and said so in the note.

**Where the passes disagree.** 27 places. `tlab compare` prints the 14 where at least two passes differ from the first. Four of them:

```
00:29.0 [wv3+wtu] ...ingrid and good morning [the] third quarter was a...  -> wv3: our the | wtu: our
00:31.4 [pk3+wtu] ...a strong one for [lumavik] revenue grew 14 percent...  -> pk3/wtu/pl: lumovic
00:37.2 [pk3+wv3+wtu] ...412 million euros and [we] saw growth in both...  -> pk3/wv3/wtu: we we
04:00.6 [wv3+wtu] ...it in the fourth [year] is that sorry is...  -> wv3/wtu: quarter and | pl: quarter
```

**A dispute the audio settles.** Helena Brandt says "fourth quarter" or "fourth year" while Tom Okafor starts to speak. The operator scored a clip that ends as he starts. Whisper large-v3 answered:

```
== fourth-only 239.2-241.0 s
   score wv3:    -0.45  and we expect to book it in the fourth quarter.
            :    -4.15  and we expect to book it in the fourth.
            :   -10.55  and we expect to book it in the fourth year.
```

Left to transcribe that clip by themselves, all four models stop at "the fourth", so the score rests partly on what the model expects to come next. The longer clip, with both voices, gives the same order, and there both Whisper models write "quarter" unprompted.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/dispute-dark.png">
  <source media="(max-width: 700px)" srcset="images/dispute-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/dispute-wide-dark.png">
  <img src="images/dispute-wide-light.png" alt="Log-likelihoods for two clips and two Whisper models. Fourth quarter is much closer to zero than fourth year every time." width="1000">
</picture>

**A dispute the audio cannot settle.** All four passes hear "so the margin guidance is changed", and every score agrees. The first half of the same sentence says that the range "stays where it was". `tlab acoustics` shows why the models are wrong: the level reads 0 for 0.74 seconds, and then the word starts at full level.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/gate-dark.png">
  <source media="(max-width: 700px)" srcset="images/gate-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/gate-wide-dark.png">
  <img src="images/gate-wide-light.png" alt="Waveform with 0.74 seconds of digital silence before the word changed, and scores where both Whisper models rate changed above unchanged." width="1000">
</picture>

The operator wrote "unchanged" from the rest of the sentence and the fact sheet, and flagged it in [the note to the reader](../demo/job/note.md) as something the recording cannot prove.

**The check.** `tlab verify` listed ten places, and each had a reason: names from the fact sheet, the notation "Q1 '27", the corrected slip "14, sorry", and "unchanged" against "changed".

**The Word file.** 23 turns, with the times taken from the passes.

<img src="images/before-after.png" alt="Two document pages side by side: the platform transcript, and the finished transcript with the names and speakers corrected." width="1000">

The first page of each, as Quick Look on macOS shows them. Word uses the fonts of the template, Arial in the built-in one.

## How it came out

Against the clean transcript in the answer key, 851 words:

| Text | Word errors | Rate |
|---|---:|---:|
| Platform transcript | 70 | 8.2% |
| Parakeet v2 | 18 | 2.1% |
| Parakeet v3 | 23 | 2.7% |
| Whisper large-v3 | 27 | 3.2% |
| Whisper turbo | 24 | 2.8% |
| Finished transcript | 0 | 0.0% |

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="images/errors-dark.png">
  <source media="(max-width: 700px)" srcset="images/errors-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="images/errors-wide-dark.png">
  <img src="images/errors-wide-light.png" alt="Bar chart of word error rates: the four passes 2.1 to 3.2%, the finished transcript 0.0% and, set apart, the platform transcript 8.2%." width="1000">
</picture>

The passes write fillers and restarts, which the clean transcript leaves out, so part of their errors here are not mishearings. Against the 858 words as spoken they make 14, 17, 22 and 19.

Words under the right speaker: 64.3% in the platform's transcript, 98.0% in the first run of the voice models, 100.0% in the finished one. That first run learnt the voices from 163 of the call's 368 seconds. Of the 494 words outside those stretches, 98.8% are right.

Fifteen checks on the planted faults:

| Check | Platform | Parakeet v2 | Parakeet v3 | Whisper large-v3 | Whisper turbo | Finished |
|---|---|---|---|---|---|---|
| The syllable the noise gate cut: "unchanged" | no | no | no | no | no | yes |
| Nine names spelled as the company spells them, at every mention | 0 of 9 | 3 of 9 | 2 of 9 | 6 of 9 | 4 of 9 | 9 of 9 |
| A restart dropped: "and we saw growth" | yes | yes | no | no | no | yes |
| A self-correction kept: "a margin of 15%" | no | no | no | no | no | yes |
| A filler that sounds like a word: "The third quarter", not "Our" | yes | yes | yes | no | no | yes |
| Notation: Q1 '27 | no | no | no | no | no | yes |
| Notation: USD 30 million | yes | yes | no | yes | no | yes |
| Notation: $32 million | yes | no | no | yes | yes | yes |
| Two figures: 1.24 billion, a little under 12% | no | yes | yes | yes | yes | yes |
| A small word that carries the meaning: "do not see a risk" | no | yes | yes | yes | yes | yes |
| No sentence that nobody said | no | yes | yes | yes | yes | yes |
| No words after the call has ended | yes | yes | yes | yes | no | yes |
| The question spoken over an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |
| "Okay." inside an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |
| "Right." inside an answer, under the analyst | no | n/a | n/a | n/a | n/a | yes |

A pass has no speakers, so the last three do not apply to it.

What still differs from the key: 17 words in punctuation or capitals, and 36 paragraphs where the key has 30. The scoring ignores both.

## What it does not show

- The call is synthetic, short and clean. A real one has worse lines, more people talking at once and voices the models have a harder time with.
- It is one call and one run by one operator.
- The platform's errors were chosen, not found. Its numbers say what was planted.
- The planted faults and the manual come from the same maker. A real call brings faults nobody thought of.

## What the run changed

The operator wrote down what the manual got wrong, and the manual and the tool changed:

- `tlab compare` never listed the places where only the platform differs, so an invented sentence and a lost "not" went unlisted. With `--all` it lists them now, 22 on this call.
- The manual said that the higher score wins. It now says to look at the clip first, because a score cannot judge a sound that is missing.
- The manual now tells you to run `tlab speakers` twice, how to tell a cut from a pause, and what the hiss of a phone line proves.

While the demo page was built, a second fault showed up: `tlab compare` lost words that a pass adds after the last word of the reference. That is fixed as well.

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
