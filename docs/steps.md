# The job, step by step

A job turns a recording into a clean verbatim transcript with the right speaker on every turn, as a Word file. If a webcast platform already made a transcript, the job is the same: the platform's text is one more opinion, not the starting point.

Everything runs on your own machine. Give each job a work folder of its own, called `WORK` below. The moving pictures show each command on the [demo call](demo.md). They are drawn from its stored output, with the waiting time cut.

## Read the material

Find the company's own material first: the slides and the report that came with the recording. Names, product names and figures are spelled there the way the company spells them, and a recogniser can only guess them. Earlier transcripts of the same series usually name the moderator. Make a list of the names and terms, because the next step can use it.

```
tlab text PLATFORM.docx
```

prints the transcript of a webcast platform, if there is one: header, heading, speaker labels and paragraphs.

## Transcribe four times

```
tlab asr AUDIO [WORK] [--lang en] [--prompt "names and terms"]
```

Four passes with four models: Cohere Transcribe, Parakeet, Whisper and Qwen3-ASR. The step writes `WORK/audio16k.wav` and one `WORK/pass_*.json` per pass, with every word, its time and its confidence. It also leaves `WORK/draft.txt`, the first pass as plain text. Without `WORK` the folder is made next to the recording: `call.mp3` gives `call-transcript`. On an Apple M4 Pro the six-minute demo call takes a little over a minute, and an hour of audio about twelve minutes.

Give the names in `--prompt`, in one line with commas. Qwen has them at hand all through the call and Whisper for the first 30 seconds. The other two models take no names. Where the others misspell a name, `qw3` now has the right one, and `tlab compare` lists the place even if no other pass differs. The other way round, a name from your list is no proof that it was said.

Cohere Transcribe knows 14 languages. For any other, such as Danish, it is left out and you get three passes.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/asr.png">
  <img src="films/asr.webp" alt="A terminal runs tlab asr on the demo call and lists the word count and the seconds of each of the four passes." width="800">
</picture>

## Find out who speaks

```
tlab speakers WORK --speaker "Name=00:01-00:52,36:00-36:35" --speaker "Other Name=01:00-22:00"
```

Give each speaker one or more stretches that are certainly theirs: the introduction, a long answer. Times may have decimals, as in `03:36.5-03:38`. The step trains a voice model per speaker on those stretches and labels every word of the first pass. It prints the median pitch per speaker, every turn, and the short stretches where another voice takes over inside a turn. Those are interjections that no pass marks, and now and then a short turn that the labels missed. One remark can be listed twice, once for each voice that fits. `tlab words WORK 03:35-03:39 --speakers` then shows who leads, and by how much. The step writes `WORK/speakers.json`.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/speakers.png">
  <img src="films/speakers.webp" alt="A terminal runs tlab speakers on the demo call and lists the turns, then the short stretches where another voice takes over." width="800">
</picture>

Longer stretches make better voice models, and each stretch must hold one voice only. So run the step twice: first with one safe stretch per speaker, then with longer ones chosen from the first result. The second time, add `--min 0.15` to list shorter interjections as well.

## See where the passes disagree

```
tlab compare WORK [--platform PLATFORM.docx] [--span 10:00-20:00] [--all]
```

Every region where the passes disagree, with the passes that differ and what each one heard. Where they disagree, there is something to listen for. Where all four agree, the text is usually right, with two exceptions that no comparison can show:

- **A name they all spell the same wrong way.** Search the passes for the names in the company's material.
- **A sound the recording does not hold.** Read what the sentence says, and whether it fits the one before. To search the whole call, run `tlab speakers` first and then `tlab acoustics WORK 00:00-06:08 > levels.txt`, with the length of your own call as the end. It writes one line for every 20 milliseconds. A level of 0 for a third of a second or more inside a sentence is worth a look. The demo's operator did it with [a short script](../demo/job/log.md#the-helper-script).

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/compare.png">
  <img src="films/compare.webp" alt="A terminal runs tlab compare on the demo call and lists the places where the passes heard different words." width="800">
</picture>

Regions where a single pass differs are hidden unless you add `--all`: that is usually the lone pass's own error. A name you gave in `--prompt` is the exception. With `--platform` the platform's wording is shown as an extra opinion, `pl`. With both, the list also holds the places where only the platform differs, which is a list of the platform's own errors.

The last line says how many places there are and how many of them are shown. All are saved in `WORK/regions.json`, but those where only the platform differs only after a run with `--all`. A number that one pass writes in words and another in digits is no disagreement.

## Settle the disputes against the audio

```
tlab score WORK jobs.json
```

For each dispute, write the candidate wordings into a jobs file:

```json
[
  {"id": "order-booking", "span": "03:55.0-04:00.8", "prompt": "Helena, will you take that?",
   "candidates": ["Sure. The contract value is about 32 million dollars, and we expect to book it in the fourth quarter.",
                  "Sure. The contract value is about 32 million dollars, and we expect to book it in the fourth year."]}
]
```

The step first lets all four models transcribe the clip freely. Then it asks Whisper and Qwen how likely each candidate is, given the audio. The higher log-likelihood fits better. `prompt` is what was said just before the clip, which gives the models their context: the sentence before, or the first part of the same sentence. A clip may be 30 seconds long at most. The scores are printed and saved in the work folder, under the name of the jobs file: `jobs.json` gives `WORK/scores_jobs.json`.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/score.png">
  <img src="films/score.webp" alt="A terminal runs tlab score on one dispute and shows that fourth quarter fits the audio better than fourth year." width="800">
</picture>

Before you read a score, look at the clip with `tlab acoustics`. A score can only judge what the recording holds. If a sound is missing, the wording without it wins, right or wrong, and all four passes will agree with it. Where there is a gap inside a word, the score does not count.

Where the sound is there, a score is evidence, not a verdict. How much it says was measured on [real calls](choosing-the-models.md#settling-a-dispute):

- Both scores and most of the passes choose the same wording: take it. It was right in 84% of such places, and in 90% where each score led by 3 or more.
- A score leads by less than 3: that is a close call, right about half the time.
- The two scores differ, or they go against three passes: do not follow them without another reason. Look closer.

Two more things to know:

- A score also holds what the model expects to come next. If no free transcription of the clip writes the word in doubt, score a longer clip as well.
- Where two people talk at once, score the place three times: a clip that ends before the second voice, one that starts at it, and one with the whole exchange. In `tlab acoustics` the second voice starts where the margin drops to about zero. If the word in doubt lies under it, the two short clips cut that word in half, and half a word can sound like another one. Test that with the same word by the same speaker elsewhere, cut the same way.

## Look closer where it stays unclear

```
tlab words WORK 33:15-33:35 [--times] [--speakers]
tlab acoustics WORK 33:13.8-33:14.7
```

`words` shows what each pass heard in a window, with times and confidence, and with `--speakers` the voice label, the margin and the pitch of every word. `acoustics` prints energy, pitch and the leading voice for every 20 milliseconds: enough to count syllables, to see an overlap, or to see that the recording holds nothing at all.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/acoustics.png">
  <img src="films/acoustics.webp" alt="A terminal runs tlab acoustics on a fraction of a second of the demo call, and the level reads zero in the middle of a sentence." width="800">
</picture>

## Write the final text

Write `final.txt` by hand. `WORK/draft.txt` is a place to start: the first pass, one sentence per line, under one speaker line. Save your version under the other name, because every run of `tlab asr` writes the draft again. A line that starts with `# ` opens a turn and names the speaker. A blank line separates paragraphs.

```
# Ingrid Dahl
Good morning, everyone, and welcome.

# Marcus Lindqvist
Thank you, Ingrid.
```

Follow the [house style](house-style.md).

## Check the final text against the passes

```
tlab verify WORK final.txt
```

Three lists come back:

- words in your text that no pass heard. Each must be a deliberate fix: a name from the company's material, a notation.
- words that the first two passes both heard and you left out. Each must be a restart, a self-correction, or a word you wrote in another way on purpose. Fillers are not listed, and a word right beside another change can be missing here.
- words that only one pass backs. These are the close calls, or only a matter of notation. Look at each once more.

When every line in the three lists has a reason, the text is done.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/verify.png">
  <img src="films/verify.webp" alt="A terminal runs tlab verify on the finished demo transcript and lists the words no pass heard, each with its place." width="800">
</picture>

## Build the Word file

```
tlab docx WORK final.txt OUT.docx --title "Lumavik Q3 2026"
tlab docx WORK final.txt OUT.docx --template PLATFORM.docx
```

Each turn gets a bold label with the speaker and the time span, taken from the passes. With `--title` the built-in template is used. With `--template` the heading, the header and the styles of an existing transcript are kept, so the corrected file looks like the one it replaces.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/docx.png">
  <img src="films/docx.webp" alt="A terminal runs tlab docx and lists the turns written to the Word file, with their times." width="800">
</picture>

## What to tell the reader

Send a short note with the file: what was fixed from the company's material, where a speaker misspoke and the slip was kept, and every place where the audio could not decide.
