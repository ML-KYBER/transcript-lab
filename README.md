# Transcript Lab

`tlab` is a command-line tool for transcripts that have to be right, such as the one of an earnings call. It transcribes a recording with four different speech models, shows the places where they disagree and helps you settle each one against the audio. You or your AI write the final text. The tool checks it and builds the Word file. The recording never leaves your machine.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/films/bench-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/films/bench-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/films/bench-dark.webp">
  <img src="docs/films/bench-light.webp" alt="Four rows of words, one per pass, move past a playhead above the waveform of the demo call. At a hatched gap in the sound all four passes show the word changed." width="1000">
</picture>

The demo call at 02:49. A noise gate cut the first syllable of "unchanged", and all four passes hear "changed". No model can bring that syllable back. `tlab acoustics` shows the gap once you look there.

## Try it

On a Mac with [Homebrew](https://brew.sh), paste these two lines into Terminal:

```
brew install uv
uvx --from git+https://github.com/ML-KYBER/transcript-lab tlab demo
```

This walks through a finished job: where four transcriptions of one call disagree, what the sound shows at one of those places, and how the final text is checked. It needs no speech models and leaves nothing in your folder. [uv](https://docs.astral.sh/uv/) gets the right Python by itself. Without Homebrew, or on Windows and Linux, [install uv](https://docs.astral.sh/uv/getting-started/installation/) first and run only the second line.

## Use it on your own recording

You need an Apple Silicon Mac with about 6.5 GB of free memory, and just under 11 GB of space for the speech models, which are downloaded the first time.

```
brew install uv ffmpeg
uv tool install "transcript-lab[mlx] @ git+https://github.com/ML-KYBER/transcript-lab"
uv tool update-shell
```

Open a new Terminal window, so that it knows the new command, and give it a recording:

```
tlab asr call.mp3
```

If you know the names in the call, add them: `tlab asr call.mp3 --prompt "names and terms from the call"`. The comparison below then shows you where a name was misheard. An hour of audio takes about twelve minutes on an Apple M4 Pro.

This makes a folder `call-transcript` next to the recording. `draft.txt` in it is the first of the four transcriptions as plain text, unchecked. Then see where the others heard something else:

```
tlab compare call-transcript
```

Correct the draft, put in who speaks and save it as `final.txt`. [The job, step by step](docs/steps.md) shows the rest, up to the Word file.

To get a newer version later: `uv tool upgrade transcript-lab`.

## Why four passes

One recogniser gives you a text without saying where it is wrong. Four give you a list of places to check. They come from four makers, because relatives make the same mistakes. On 22 stretches of real earnings calls, this set of four [came out best of 35](docs/choosing-the-models.md).

On the [demo call](docs/demo.md) the first pass is wrong in 12 places. In 11 of them another pass differs, so the comparison takes you there. The last is the kind that no comparison can show: the syllable in the picture above. A name can be like that too, when all four spell it the same wrong way. You find those by reading what the sentence says, and with the company's own material. The [gotchas](docs/gotchas.md) explain how.

## How a job goes

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
  <source media="(max-width: 700px)" srcset="docs/images/pipeline-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-wide-dark.svg">
  <img src="docs/images/pipeline-wide-light.svg" alt="Flow diagram from left to right: the recording, four passes with Cohere Transcribe, Parakeet, Whisper and Qwen3-ASR, the evidence (speakers, disagreements, scores, a closer look), the operator who writes the final text, a check that sends findings back to the operator, and the Word file." width="1000">
</picture>

| Command | What it does |
|---|---|
| `tlab asr` | transcribes the recording four times, with Cohere Transcribe 2.0, Parakeet v3, Whisper large-v3 and Qwen3-ASR 1.7B, and leaves a draft |
| `tlab text` | prints a transcript you already have, such as the webcast platform's |
| `tlab speakers` | labels every word by voice, from stretches you mark as certain |
| `tlab compare` | lists the places where the passes disagree |
| `tlab score` | measures how well each candidate wording fits the audio |
| `tlab words` and `tlab acoustics` | show a few seconds up close |
| `tlab verify` | checks your final text against the passes |
| `tlab docx` | builds the Word file |

## The demo

[`demo/`](demo/) holds a whole job that you can open without running a model: a six-minute earnings call of an invented company, with synthetic voices, planted faults and an answer key.

The job was done blind, with only the manual and the material a real job would have. The operator was a language model, not a person. Against the 851 words of the answer key:

| Text | Word errors | Rate |
|---|---:|---:|
| Platform transcript | 70 | 8.2% |
| Cohere Transcribe 2.0 | 19 | 2.2% |
| Parakeet v3 | 23 | 2.7% |
| Whisper large-v3 | 24 | 2.8% |
| Qwen3-ASR 1.7B | 12 | 1.4% |
| Finished transcript | 0 | 0.0% |

The numbers come from [`demo/score.py`](demo/score.py). Two things to keep in mind:

- The platform transcript was written for this demo, with planted errors. Its row shows what was planted, and nothing about any real platform.
- No word errors on a short, clean, synthetic call is not a promise. Real calls are harder.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="docs/images/speakers-dark.png">
  <source media="(max-width: 700px)" srcset="docs/images/speakers-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/speakers-wide-dark.png">
  <img src="docs/images/speakers-wide-light.png" alt="Three speaker timelines of the demo call: the answer key, the first run of the voice models with three short errors, and the platform transcript, wrong for long stretches, mainly between minutes 1 and 3." width="1000">
</picture>

[The write-up](docs/demo.md) goes through the job with real output, and there is [a silent film of about a minute](docs/films/walkthrough.mp4). To move through the call yourself, clone the repository and open `lab/index.html` in a browser. Nothing is loaded from elsewhere.

To run the commands yourself on the stored job:

```
git clone https://github.com/ML-KYBER/transcript-lab
cd transcript-lab/demo/job
uv run tlab compare work --platform ../call/platform-transcript.docx
uv run tlab words work 02:47-02:52
uv run tlab acoustics work 02:49.4-02:50.4
uv run tlab verify work final.txt
```

## What it does not do

- It does not finish a transcript for you. Somebody has to read the disputes, write the text and answer for it.
- It does not find the speakers by itself. You give each one a stretch that is certainly theirs.
- It cannot recover what the recording does not hold.

[Limits](docs/limits.md) has the rest.

## Documentation

- [The job, step by step](docs/steps.md), with the [house style](docs/house-style.md) and the [gotchas](docs/gotchas.md)
- [How it works](docs/how-it-works.md), [why these four models](docs/choosing-the-models.md), the [data formats](docs/data.md) and the [decisions](docs/decisions/README.md) behind them
- [The demo](docs/demo.md) and [how it is tested](docs/testing.md)
- [Glossary](docs/glossary.md)
- [Privacy](docs/privacy.md) and [limits](docs/limits.md)

## Rights

The code and the demo are under the [MIT licence](LICENSE). The demo call is synthetic: no person was recorded, and the company, the people and the figures are invented. The models and libraries have [licences of their own](THIRD-PARTY.md).
