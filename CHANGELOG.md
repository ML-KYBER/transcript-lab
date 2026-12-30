# Changelog

## 1.2.0, 2026-12-30

- Two new models. Cohere Transcribe 2.0 takes the place of Parakeet v2, and Qwen3-ASR 1.7B that of Whisper large-v3 turbo. The passes are now called `co2`, `pk3`, `wv3` and `qw3`, and `co2` is the first. A work folder made with an earlier version still works: `tlab compare WORK --ref pk2` gives the list as it was.
- To update: `uv tool upgrade transcript-lab`. The next run downloads the two new models, about 5 GB.
- `bench/` measures the choice on 22 stretches of real earnings calls. [Choosing the models](docs/choosing-the-models.md) has the results.
- `--prompt` now helps all through the call: Qwen has the names at hand in every stretch, and `tlab compare` lists a place where one of them was written differently even if only one pass has it right.
- `tlab score` asks Whisper and Qwen, two models with different habits, instead of two versions of Whisper.
- `tlab verify` lists what the first two passes both heard and the final text leaves out.
- `tlab compare` and `tlab verify` read a number in words as the same number in digits, because Qwen and Parakeet now and then write a whole stretch that way. `tlab compare` also says how many of the places it shows.
- `tlab asr` needs far less memory: 6.0 GB at most on the demo call, against 16.9 GB with version 1.1. It takes about the same time.
- The two new models are fetched at one fixed version each, the one that was measured.
- The demo job was done again with the new passes, blind as before. What its operator found unclear is now in the manual, such as how to search a call for a sound that is missing.

## 1.1.0, 2026-12-30

- `tlab demo` walks through the finished demo job, without a clone and without models.
- `tlab asr` makes its own folder next to the recording and leaves `draft.txt`, the first pass as plain text.
- The install steps use uv, which gets the right Python by itself. The old steps failed on a Mac with only Apple's Python 3.9.

## 1.0.0, 2026-12-29

The first public version. The tool was in private use before that.

- The `tlab` command with `asr`, `text`, `speakers`, `compare`, `score`, `words`, `acoustics`, `verify` and `docx`.
- Four passes from two model families, run locally with MLX.
- Speaker labels from voice models trained on stretches you choose.
- A Word file from a final transcript, from the built-in template or your own.
- A synthetic demo call with its work folder, a flawed platform transcript, a fact sheet and an answer key.
- Docs, tests, figures, short films and a static page that shows the demo.

The commits of 29 December were put together afterwards from the log of that day's work, and each one holds its files as they were at that time. Left out are a trial version of the demo job, an earlier take of the walkthrough film and one line with a path in the job's log.
