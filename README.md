# Transcript Lab

`tlab` is a command-line tool for transcripts that have to be right, such as the one of an earnings call. It transcribes a recording four times with two families of speech models, shows the places where they disagree and helps you settle each one against the audio. You write the final text. The tool checks it and builds the Word file. The recording never leaves your machine.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/films/bench-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/films/bench-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/films/bench-dark.webp">
  <img src="docs/films/bench-light.webp" alt="Four rows of words, one per pass, move past a playhead above the waveform of the demo call. At a hatched gap in the sound all four passes show the word changed." width="1000">
</picture>

The demo call at 02:49. A noise gate cut the first syllable of "unchanged", and all four passes hear "changed". No model can bring that syllable back. `tlab acoustics` shows the gap once you look there.

## Why four passes

One recogniser gives you a text without saying where it is wrong. Four give you a list of places to check.

On the [demo call](docs/demo.md) the first pass is wrong in 11 places. In 8 of them another pass differs, so the comparison takes you there. The other three are the kind that no comparison can show: two names that all four spell the same wrong way, and the syllable in the picture above. Those you find with the company's own material and by reading what the sentence says. The [gotchas](docs/gotchas.md) explain how.

## How a job goes

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
  <source media="(max-width: 700px)" srcset="docs/images/pipeline-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-wide-dark.svg">
  <img src="docs/images/pipeline-wide-light.svg" alt="Flow diagram from left to right: the recording, four passes in the Parakeet and Whisper families, the evidence (speakers, disagreements, scores, a closer look), the operator who writes the final text, a check that sends findings back to the operator, and the Word file." width="1000">
</picture>

| Command | What it does |
|---|---|
| `tlab asr` | transcribes the recording four times: Parakeet v2 and v3, Whisper large-v3 and turbo |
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
| Parakeet v2 | 18 | 2.1% |
| Parakeet v3 | 23 | 2.7% |
| Whisper large-v3 | 27 | 3.2% |
| Whisper turbo | 24 | 2.8% |
| Finished transcript | 0 | 0.0% |

The numbers come from [`demo/score.py`](demo/score.py). Two things to keep in mind:

- The platform transcript was written by hand for this demo, with planted errors. Its row shows what was planted, and nothing about any real platform.
- No word errors on a short, clean, synthetic call is not a promise. Real calls are harder.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="docs/images/speakers-dark.png">
  <source media="(max-width: 700px)" srcset="docs/images/speakers-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/speakers-wide-dark.png">
  <img src="docs/images/speakers-wide-light.png" alt="Three speaker timelines of the demo call: the answer key, the first run of the voice models with four short errors, and the platform transcript, wrong for long stretches, mainly between minutes 1 and 3." width="1000">
</picture>

[The write-up](docs/demo.md) goes through the job with real output, and there is [a silent film of about a minute](docs/films/walkthrough.mp4). To move through the call yourself, clone the repository and open `lab/index.html` in a browser. Nothing is loaded from elsewhere.

## Try it on the stored job

You need Python 3.12 or later. No models and no Apple Silicon.

```
git clone https://github.com/ML-KYBER/transcript-lab
cd transcript-lab
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cd demo/job
tlab compare work --platform ../call/platform-transcript.docx
tlab words work 02:47-02:52
tlab acoustics work 02:49.4-02:50.4
tlab verify work final.txt
cd ../..
```

## Use it on your own recording

The four passes and the scoring run on an Apple Silicon Mac. You also need ffmpeg (`brew install ffmpeg`) and just under 10 GB for the models, which are downloaded on first use.

```
pip install -e ".[mlx]"
tlab asr call.mp3 ~/transcripts/my-call --prompt "names and terms from the call"
```

The second path is the work folder of the job. Keep it outside the clone, so that nothing from a recording can end up in a commit. Then follow [the job, step by step](docs/steps.md).

## What it does not do

- It does not finish a transcript for you. Somebody has to read the disputes, write the text and answer for it.
- It does not find the speakers by itself. You give each one a stretch that is certainly theirs.
- It cannot recover what the recording does not hold.

[Limits](docs/limits.md) has the rest.

## Documentation

- [The job, step by step](docs/steps.md), with the [house style](docs/house-style.md) and the [gotchas](docs/gotchas.md)
- [How it works](docs/how-it-works.md), the [data formats](docs/data.md) and the [decisions](docs/decisions/README.md) behind them
- [The demo](docs/demo.md) and [how it is tested](docs/testing.md)
- [Glossary](docs/glossary.md)
- [Privacy](docs/privacy.md) and [limits](docs/limits.md)

## Rights

The code and the demo are under the [MIT licence](LICENSE). The demo call is synthetic: no person was recorded, and the company, the people and the figures are invented. The models and libraries have [licences of their own](THIRD-PARTY.md).
