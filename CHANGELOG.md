# Changelog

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
