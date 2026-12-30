# Transcript Lab

`tlab` makes transcripts that have to be right, such as the one of a live financial earnings call of a listed company. It transcribes a recording with four different speech models, finds out who speaks and marks the places where the models disagree. You or your AI write the final text. The tool checks it and makes the Word file, the subtitles or a page to read along. The recording never leaves your machine.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/films/edit-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/films/edit-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/films/edit-dark.webp">
  <img src="docs/films/edit-light.webp" alt="The page of tlab edit on the demo call. On the left the transcript with its speakers and the doubtful words marked, on the right one place after the other with the wordings the four models heard. A pointer clicks the right one, a word is typed at a silence, and a speaker gets a name." width="1000">
</picture>

## Try it

[Open the demo call in your browser](https://ml-kyber.github.io/transcript-lab/lab/edit.html). It is the page you work on, with a six-minute call of an invented company.

Or run it yourself. On a Mac with [Homebrew](https://brew.sh), paste these two lines into Terminal:

```
brew install uv
uvx --from git+https://github.com/ML-KYBER/transcript-lab tlab demo
```

It needs no speech models. [uv](https://docs.astral.sh/uv/) gets the right Python by itself, and `uv cache clean` throws away the 0.7 GB it downloaded. Without Homebrew, or on Windows and Linux, [install uv](https://docs.astral.sh/uv/getting-started/installation/) first and run only the second line.

## Use it on your own recording

You need an Apple Silicon Mac with about 7 GB of free memory, and just under 11 GB of space for the speech models, which are downloaded the first time.

```
brew install uv ffmpeg
uv tool install "transcript-lab[mlx] @ git+https://github.com/ML-KYBER/transcript-lab"
uv tool update-shell
```

Open a new Terminal window, so that it knows the new command, and give it a recording:

```
tlab asr call.mp3
tlab edit call-transcript
```

The first line transcribes the call and finds the speakers. An hour of audio takes about eleven minutes on an Apple M4 Pro. The second opens a page in your browser. It takes you from one doubtful place to the next, plays it and shows what each model heard, and you click what was said. The page also names the speakers and makes the files.

You do not have to keep it. `tlab uninstall` takes the tool and its 11 GB of speech models off your Mac again. Your transcripts stay, and so do uv and ffmpeg. For the next recording you paste the same lines again, and it downloads the models once more.

| Good to know | |
|---|---|
| Slides or a report with the names in it | `tlab asr call.mp3 --material slides.pdf report.pdf` |
| Only a quick draft | `tlab asr call.mp3 --quick` takes about two minutes for an hour of audio, and 3 GB of models |
| Danish | `tlab asr call.mp3 --lang da` |
| Let an AI do the work | give it the folder `call-transcript` and ask it to follow `instructions.md` |
| Right-click a recording in Finder | run `tlab finder` once |
| A newer version | `uv tool upgrade transcript-lab` |

[The job, step by step](docs/steps.md) has the rest.

## Why four models

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/films/bench-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/films/bench-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/films/bench-dark.webp">
  <img src="docs/films/bench-light.webp" alt="Four rows of words, one per model, move past a playhead above the waveform of the demo call. At a hatched gap in the sound all four show the word changed." width="1000">
</picture>

One model gives you a text without saying where it is wrong. Four give you a list of places to check. They come from four makers, because models of one family share more of their mistakes. [Which four, and why](docs/choosing-the-models.md), was measured on real earnings calls.

No comparison finds everything. At 02:49 of the demo call a noise gate cut the first syllable of "unchanged", and all four hear "changed". No model can bring that syllable back. The tool marks the silence, and you read what the sentence says. A name can be like that too, when all four spell it the same wrong way: you find those with the company's own material. The [gotchas](docs/gotchas.md) explain how.

## How a job goes

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
  <source media="(max-width: 700px)" srcset="docs/images/pipeline-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-wide-dark.svg">
  <img src="docs/images/pipeline-wide-light.svg" alt="Flow diagram from left to right: the recording, four models and the speakers, a draft with every doubtful place marked, you or your AI who settle the places, a check, and the files." width="1000">
</picture>

| Command | What it does |
|---|---|
| `tlab asr` | transcribes the recording with four models, finds the speakers, and writes a draft and a worksheet with every doubtful place |
| `tlab edit` | opens the page where you finish the text |
| `tlab verify` | checks the final text against the models |
| `tlab docx`, `tlab srt`, `tlab page` | make the Word file, the subtitles, and a web page with the text and the sound |
| `tlab finder` | puts Transcribe in the right-click menu of Finder |
| `tlab uninstall` | takes the tool and its speech models off your Mac again |
| `tlab compare`, `tlab words`, `tlab acoustics`, `tlab score`, `tlab speakers`, `tlab text` | look closer where a place stays unclear, or check a webcast platform's transcript |

## How good is it

The draft is what the tool writes by itself. The finished text is that draft after the doubtful places were settled. In these two jobs a language model did that, with only the manual and the material a real job would have. It could not listen: it read what the tool prints.

| | Errors in the draft | Errors in the finished text |
|---|---:|---:|
| Real call, 15 minutes | 4.5% of the words | 2.2% of the words |
| Demo call, 6 minutes | 2.2% of the words | none |

- **The real call** is from a public set of earnings calls whose text was corrected by hand. The speakers are on the phone, and there was no material with it. The count is strict: every small word, slip and repeat has to be the same. Most of the 38 errors left in its 1,721 words are of that kind, such as "these" for "this". No name and no figure is wrong, and in a few places it is the corrected text that looks wrong.
- **The demo call** is short, clean and synthetic, and the company's fact sheet was there. No errors there is not a promise.

The numbers come from [`demo/score.py`](demo/score.py) and [`bench/finished.py`](bench/finished.py). [The demo's write-up](docs/demo.md) goes through both jobs, and there is [a silent film of about a minute](docs/films/walkthrough.mp4). [`demo/`](demo/) holds the recording, the job and the answer key.

## What it does not do

- It does not finish a transcript for you. Somebody has to settle the doubtful places, read the text and answer for it.
- It cannot recover what the recording does not hold.
- It cannot show a mistake that all four models make in a sentence that still makes sense.

[Limits](docs/limits.md) has the rest.

## Documentation

- [The job, step by step](docs/steps.md), with the [house style](docs/house-style.md) and the [gotchas](docs/gotchas.md)
- [How it works](docs/how-it-works.md), [the models and why they were chosen](docs/choosing-the-models.md), the [data formats](docs/data.md) and the [decisions](docs/decisions/README.md) behind them
- [The demo](docs/demo.md) and [how it is tested](docs/testing.md)
- [Glossary](docs/glossary.md)
- [Privacy](docs/privacy.md) and [limits](docs/limits.md)

## Rights

The code and the demo are under the [MIT licence](LICENSE). The demo call is synthetic: no person was recorded, and the company, the people and the figures are invented. The models and libraries have [licences of their own](THIRD-PARTY.md).
