# Testing

One command runs every check, from the repository:

```
bash tools/check.sh
```

It runs `ruff check .`, then `python tools/hygiene.py`, then `pytest`, and stops at the first failure. It uses the Python on your PATH, so activate the environment first. It needs git, but no models, no ffmpeg and no network. The same command runs on every push and pull request (`.github/workflows/checks.yml`). There a clean Mac also installs the tool the way the README does and runs `tlab demo`.

## What the tests cover

| Files | What they check |
|---|---|
| `tests/test_passes.py`, `test_compare.py`, `test_speakers.py`, `test_docx.py`, `test_cli.py` | single functions and commands on small made-up input |
| `tests/test_golden.py` | the commands on a copy of the stored demo job, and the scoring against `demo/results.json` |
| `tests/test_docs.py` | links and pictures in every page, every `tlab` command and option in the docs, the result tables in `docs/demo.md` |
| `tests/test_hygiene.py` | the hygiene script itself |
| `tests/test_lab_data.py` | the data of the demo page is what `tools/build_lab_data.py` builds |

The golden tests compare printed output byte for byte. The voice models give floating point results that can differ between processors and library versions, so `speakers` is checked differently: at least 99% of the words must carry the same speaker as in the stored `speakers.json`. `acoustics` must read 0 inside the silence planted in the demo call.

## Hygiene

`tools/hygiene.py` looks at every file git tracks or would track. It reports dashes and dot dividers, headings in capitals, comments and docstrings, paths into a home folder or a drive, strings that look like keys, files over 12 MB, symbolic links and pictures or films under `docs/` that no page uses. In `lab/data.js`, which is generated, it looks only for paths and keys.

## Rewriting the golden files

When the output of a command is meant to change:

```
python tests/update_golden.py
```

Read the difference in `tests/golden/` before you keep it.

## What is not tested

The model runs: `tlab asr`, and the transcribing and scoring inside `tlab score`. They need an Apple Silicon Mac and several gigabytes of model weights, which the test machine does not have. The tests use the passes and scores stored in `demo/job/work/` instead, and only check that both commands stop with a clear message without the model libraries, and that `score` refuses a clip that is too long. A change to `asr.py` or to the model calls in `score.py` has to be tried by hand on a Mac.
