# The job, step by step

A job turns a recording into a clean verbatim transcript with the right speaker on every turn, as a Word file. If a webcast platform already made a transcript, the job is the same: the platform's text is one more opinion, and usually the weakest.

Everything runs on your own machine. Give each job a work folder of its own, called `WORK` below.

## 1. Transcribe four times

```
tlab asr AUDIO WORK [--lang en] [--prompt "names and terms"]
```

Four passes from two model families: Parakeet v2 and v3, Whisper large-v3 and turbo. Parakeet v2 is English only, so other languages get three passes. Count on about 12 minutes per hour of audio; the six-minute demo call takes about a minute. The step writes `WORK/audio16k.wav` and one `WORK/pass_*.json` per pass, with every word, its time and its confidence.

## 2. Read the material

```
tlab text PLATFORM.docx
```

prints a platform transcript: header, heading, speaker labels and paragraphs. Then find the company's own material, the slides and the report that came with the recording. Names, product names and figures are spelled there the way the company spells them, and no recogniser knows them. Earlier transcripts of the same series usually name the moderator.

## 3. Find out who speaks

```
tlab speakers WORK --speaker "Name=00:01-00:52,36:00-36:35" --speaker "Other Name=01:00-22:00"
```

Give each speaker one or more stretches that are certainly theirs: the introduction, a long answer. The step trains a voice model per speaker on those stretches and labels every word of the first pass. It prints the median pitch per speaker, every turn, and the short stretches where another voice takes over inside a turn. Those are the interjections that no pass marks. It writes `WORK/speakers.json`.

Longer stretches make better voice models, and each stretch must hold one voice only.

## 4. See where the passes disagree

```
tlab compare WORK [--platform PLATFORM.docx] [--span 10:00-20:00] [--all]
```

Every region where the passes disagree, with the passes that differ and what each one heard. Where four independent passes agree, the text is almost always right. Where they disagree, there is something to listen for. Regions where a single pass differs are hidden unless you add `--all`: that is usually the lone pass's own error. With `--platform` the platform's wording is shown as an extra opinion, `pl`.

## 5. Settle the disputes against the audio

```
tlab score WORK jobs.json
```

For each dispute, write the candidate wordings into a jobs file:

```json
[
  {"id": "guidance", "span": "02:46.0-02:51.5", "prompt": "The margin range of 14 to 15% stays where it was,",
   "candidates": ["so the margin guidance is changed.", "so the margin guidance is unchanged."]}
]
```

The step first lets all four models transcribe the clip freely. Then it asks both Whisper models how likely each candidate is, given the audio. The higher log-likelihood wins. A gap under about 1.5 is a close call. `prompt` is the sentence before the clip, which gives the model its context.

## 6. Look closer where it stays unclear

```
tlab words WORK 33:15-33:35 [--times] [--speakers]
tlab acoustics WORK 33:13.8-33:14.7
```

`words` shows what each pass heard in a window, with times and confidence, and with `--speakers` the voice label, the margin and the pitch of every word. `acoustics` prints energy, pitch and the leading voice for every 20 milliseconds: enough to count syllables, to see an overlap, or to see that the recording holds nothing at all.

## 7. Write the final text

Write `final.txt` by hand, starting from the pass you trust most. A line that starts with `# ` opens a turn and names the speaker. A blank line separates paragraphs.

```
# Ingrid Dahl
Good morning, everyone, and welcome.

# Marcus Lindqvist
Thank you, Ingrid.
```

Follow the [house style](house-style.md).

## 8. Check the final text against the passes

```
tlab verify WORK final.txt
```

Three lists come back:

- words in your text that no pass heard. Each must be a deliberate fix: a name from the company's material, a notation.
- words that both model families heard and you left out. Each must be a filler, a restart or a self-correction.
- words that only one pass backs. These are the close calls. Look at each once more.

When every line in the three lists has a reason, the text is done.

## 9. Build the Word file

```
tlab docx WORK final.txt OUT.docx --title "Lumavik Q3 2026"
tlab docx WORK final.txt OUT.docx --template PLATFORM.docx
```

Each turn gets a bold label with the speaker and the time span, taken from the passes. With `--title` the built-in template is used. With `--template` the heading, the header and the styles of an existing transcript are kept, so the corrected file looks like the one it replaces.

## What to tell the reader

Send a short note with the file: what was fixed from the company's material, where a speaker misspoke and the slip was kept, and every place where the audio could not decide.
