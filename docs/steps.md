# The job, step by step

A job turns a recording into a clean verbatim transcript with the right speaker on every turn. `tlab asr` makes a draft and marks every doubtful place in it. You or your AI settle those places. Then the tool checks the text and makes the files.

Everything runs on your own machine. Each job has a folder of its own, called `WORK` below. The moving pictures show the commands on the [demo call](demo.md). They are drawn from its stored output, with the waiting time cut.

## Read the material

Look for the company's own material first: the slides and the report that came with the recording. Names, products and figures are spelled there the way the company spells them, and a recogniser can only guess them. The next step reads the names from those files by itself. Earlier transcripts of the same series often name the people who only speak a sentence or two.

No material? Run the next step without it and read the first two minutes of the draft. Look up the company and the people, and run the step again with `--prompt "Name, Name"`. Only the two models that take names run again.

## Transcribe

```
tlab asr call.mp3 --material slides.pdf report.pdf
```

This makes a folder `call-transcript` next to the recording, with:

- `draft.txt`: the text with its speakers, not checked.
- `worksheet.md`: the same text with a mark at every doubtful place, and what each model heard there.
- `instructions.md`: how to get from the worksheet to the final text, written for an AI.

Four models transcribe the recording: Cohere Transcribe, Parakeet, Whisper and Qwen3-ASR. The first one gives the draft and the others are its critics. The step also finds out who speaks when. It calls the voices "Speaker 1", "Speaker 2" and so on, and you give them their names later.

An hour of audio takes about eleven minutes on an Apple M4 Pro. If you run the step again, it only does what is not there yet.

| Option | What it is for |
|---|---|
| `--material FILES` | takes the names from slides, a report or a list (.pdf, .pptx, .docx, or plain text such as .txt and .md) and prints them. Two of the models are told to expect them, and a place where a name was misheard gets a mark |
| `--prompt "Ada One, EBITDA"` | names and terms you type yourself |
| `--lang da` | the language, English if you say nothing. For Danish, Whisper writes the draft and [Edda](choosing-the-models.md), a model trained on Danish, checks it. If you forgot it, run the step again with it, and it starts over |
| `--quick` | only the first model and the speakers: a draft in about two minutes for an hour of audio (five in Danish), without marks for the words. Run the step again without it, and the other three models are added |

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/asr.png">
  <img src="films/asr.webp" alt="A terminal runs tlab asr on the demo call. It lists the seconds of each of the four models, the voices it found and the number of places to check." width="800">
</picture>

## Settle the doubtful places

Most of the text needs nothing. What needs you is in the marks. There are two ways to do it, and you can go from one to the other at any time.

### In the browser

```
tlab edit WORK
```

This opens a page in your browser. It comes from your own Mac and nobody else can reach it.

- **Places.** The page takes you from one doubtful place to the next: numbers, names and every "not" first, small words last. It plays the place and shows what each model heard. Click the wording that was said, or press its number. You can also type your own.
- **Speakers.** Type each name once, and it changes everywhere.
- **Turns and text.** Click any word to hear it, to start a new paragraph there, to give the rest to another speaker, or to edit the text.
- **Check and files.** The page compares your text with the models, and makes the Word file, the subtitles and a page with the sound. If you change the Word file yourself and make it again, yours is kept with `-before` in its name.

Every change is saved at once in `WORK/final.txt`.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="films/edit-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="films/edit-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="films/edit-dark.webp">
  <img src="films/edit-light.webp" alt="The page of tlab edit on the demo call: the transcript with doubtful words marked on the left, and on the right one place after the other with the wordings the models heard." width="1000">
</picture>

### With an AI

Give your AI the work folder and the company's material, and ask it to follow `instructions.md`. It writes `final.txt`. If it can run commands on your Mac, it can also look at the sound and check its own text. Open `tlab edit` afterwards to hear the places it was not sure about.

An AI that runs online reads the whole transcript there. See [privacy](privacy.md).

### Three kinds of marks need more than a choice

- **Silence in a sentence.** The recording holds nothing at all for a moment. Part of a word can be gone, and then every model hears the same wrong word. Read what the sentence says, and whether it fits the one before.
- **Another voice.** Somebody else is heard inside a turn. If the words there are theirs, one click moves them. If it is a short "Yes." that no model wrote down, type it. If it is nothing, leave it.
- **A name.** The models may all be wrong about it. The company's material decides.

What carries no mark is usually right: on [real calls](choosing-the-models.md#four-together) 99 words in a hundred. The rest no comparison can show, such as a name that all four models spell the same wrong way. So read the text once from start to end, with the material beside you. Follow the [house style](house-style.md).

## Check the text

The page has a button for this. In Terminal it is:

```
tlab verify WORK
```

Three lists come back:

- words in your text that no model heard. Each must be a deliberate fix: a name from the company's material, a notation.
- words that the first two models both heard and you left out. Each must be a restart, a self-correction, or a word you wrote in another way on purpose. Fillers are not listed, and a word right beside another change can be missing here.
- words that only one model backs. These are the close calls, or only a matter of notation. Look at each once more.

When every line has a reason, the text is done.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/verify.png">
  <img src="films/verify.webp" alt="A terminal runs tlab verify on the finished demo transcript and lists the words no model heard, each with its place." width="800">
</picture>

## Make the files

The page has buttons for these too.

```
tlab docx WORK --title "Lumavik Q3 2026"
tlab srt WORK
tlab page WORK --title "Lumavik Q3 2026"
```

- **`docx`** makes the Word file. Each turn gets a label with the speaker and the time. With `--template PLATFORM.docx` it keeps the heading, the header and the styles of a transcript you already have, so the new file looks like the one it replaces.
- **`srt`** makes subtitles, as `.srt` and `.vtt`: two lines of 42 characters at most, never more than one speaker in a subtitle, and breaks where the sentence breaks. For subtitles in another language, have the `.txt` file it writes translated line by line and run `tlab srt WORK --translation FILE`. They get the same times.
- **`page`** makes one web page with the text and the sound. A click on a word plays it, and a sentence you select is copied with its speaker and time. It works without internet. The whole recording is inside, so share it with the same care.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/docx.png">
  <img src="films/docx.webp" alt="A terminal runs tlab docx and lists the turns written to the Word file, with their times." width="800">
</picture>

## What to tell the reader

Send a short note with the file: what was fixed from the company's material, where a speaker misspoke and the slip was kept, and every place where the audio could not decide.

## When you are done

```
tlab uninstall
```

You do not have to keep the tool between two calls. This takes it off your Mac again: the speech models, the tool with its libraries, and Transcribe in the menu of Finder. It shows what goes and asks first. Your recordings, transcripts and work folders stay.

uv and ffmpeg stay too, because other programs may need them. uv also keeps its Python and a copy of this repository, 160 MB together. If you have no other use for any of it, this removes the rest:

```
uv cache clean
uv python uninstall --all
brew uninstall uv ffmpeg
```

What is left then does no harm: a few empty folders, some small log files of the downloads in `~/.cache/huggingface`, and one line that uv added to `~/.zshenv`.

For the next call, install it again the way [the README](../README.md#use-it-on-your-own-recording) says. The models are then downloaded again, and so they are for any other program that uses the same ones.

# To look closer

You need none of this for an ordinary call. It helps where a place stays unclear, and an AI that can run commands will want it.

## What was heard, and what the recording holds

```
tlab words WORK 33:15-33:35 [--times] [--speakers]
tlab acoustics WORK 33:13.8-33:14.7
```

`words` shows what each model heard in a stretch, with times and confidence, and with `--speakers` the voice of every word and its lead over the next one. Cut a clip by the times of `co2`, which are the closest. `acoustics` prints energy, pitch and the leading voice for every 20 milliseconds: enough to count syllables, to see two people talk at once, or to see that the recording holds nothing at all.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/acoustics.png">
  <img src="films/acoustics.webp" alt="A terminal runs tlab acoustics on a fraction of a second of the demo call, and the level reads zero in the middle of a sentence." width="800">
</picture>

## Every place where the models differ

```
tlab compare WORK [--span 10:00-20:00] [--all]
```

This lists the places in the order of the call, with the models that differ and what each one heard. A place gets into the list, and into the worksheet, when two or more models differ from the draft, when Parakeet or Qwen differs alone, or when a model wrote a name you gave. Two ways of writing the same words are no difference, such as a number in words and in digits, or British and American spelling. `--all` adds the places where one other model stands alone, which is usually that model's own error.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/compare.png">
  <img src="films/compare.webp" alt="A terminal runs tlab compare on the demo call and lists the places where the models heard different words." width="800">
</picture>

## How well a wording fits

```
tlab score WORK jobs.json
```

Write the wordings you doubt between into a jobs file:

```json
[
  {"id": "fourth-before", "span": "03:55.6-04:00.9", "prompt": "Helena, will you take that? Sure.",
   "candidates": ["The contract value is about 32 million dollars, and we expect to book it in the fourth quarter.",
                  "The contract value is about 32 million dollars, and we expect to book it in the fourth year."]}
]
```

First all models transcribe the clip freely. Then Whisper and Qwen say how likely each wording is, given the sound. Closer to zero is better. `prompt` is what was said just before the clip. A clip may be 30 seconds long at most. The scores go to `WORK/scores_jobs.json`, after the name of the jobs file.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/score.png">
  <img src="films/score.webp" alt="A terminal runs tlab score on one dispute and shows that fourth quarter fits the audio better than fourth year." width="800">
</picture>

A score is evidence, not a verdict. On [real calls](choosing-the-models.md#settling-a-dispute) the draft was right in 73% of the disputed places, and going by the scores alone was no better. So keep the draft unless you hear something else, and score a place that matters and stays unclear:

- Look at the clip with `tlab acoustics` first. A score can only judge what the recording holds. Where there is a gap inside a word, it does not count.
- A lead of less than 3 is a close call, right about half the time.
- Where both scores choose the draft, it was right in 84% of the places. Where both choose other words, the draft was right in 25 of 55 places and the other words in 24. So scores against the draft are a reason to listen, not to change it.
- Where the two scores disagree, they cancel each other out. The draft was right in 84 of those 122 places. Go by the sound and the sentence.
- What the models write freely tells more than the score when the clip is very short: two to six words leave no sentence to put right. Take a longer clip as well, and where the two disagree go by the sound.
- No score can tell whether a word was said twice. Both models tend to prefer the text without the repeat. Count the rises in `tlab acoustics`, or take a clip that ends just before the second one.
- A score also holds what the model expects to come next. If no free transcription of the clip writes the word in doubt, score a longer clip as well.
- Where two people talk at once, score the place three times: a clip that ends before the second voice, one that starts at it, and one with the whole exchange. If the second voice starts on the word in doubt, only the last one counts.

## Speakers by hand

`tlab asr` finds the voices by itself. If two people with like voices end up under one name, tell the tool who is who:

```
tlab speakers WORK --speaker "Ingrid Dahl=00:01-00:52,36:00-36:35" --speaker "Marcus Lindqvist=01:00-22:00"
```

Give each speaker one or more stretches that are certainly theirs and hold no other voice, such as the introduction or a long answer. The step learns the voices from those stretches, labels every word again and writes a new draft and worksheet. Longer stretches work better, so run it twice: first with one safe stretch for each, then with longer ones chosen from the result. Do it before you start on the text: once there is a `final.txt`, the speakers in it stay as they are.

Without `--speaker`, `tlab speakers WORK` finds the voices by itself again. Both ways list the turns, and the short stretches where another voice is heard inside a turn.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="films/speakers.png">
  <img src="films/speakers.webp" alt="A terminal runs tlab speakers on the demo call and lists the turns, then the short stretches where another voice is heard." width="800">
</picture>

## Check a platform's transcript

Webcast platforms often send a transcript of their own. To see how good it is before you use it:

```
tlab compare WORK --platform PLATFORM.docx
```

The report says how many of its words are wrong at the least, and lists the numbers, names and lost "not"s that differ from what the models heard, sentences nobody said, paragraphs broken inside a sentence, and speakers whose name covers more than one voice. It is saved as `WORK/platform-check.txt`. `tlab text PLATFORM.docx` prints the transcript itself.
