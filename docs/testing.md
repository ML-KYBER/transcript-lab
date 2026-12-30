# Testing

One command runs every check, from the repository:

```
bash tools/check.sh
```

It runs `ruff check .`, then `python tools/hygiene.py`, then `pytest`, and stops at the first failure. It uses the Python on your PATH, so activate the environment first. It needs git, but no models, no ffmpeg and no network. The same command runs on every push and pull request (`.github/workflows/checks.yml`). There a clean Mac also installs the tool the way the README does, runs `tlab demo --terminal`, loads the model libraries without downloading a model, and takes everything off again with `tlab uninstall`, uv and ffmpeg included.

## What the tests cover

| Files | What they check |
|---|---|
| `tests/test_passes.py`, `test_places.py`, `test_asr.py`, `test_speakers.py`, `test_voices.py`, `test_worksheet.py`, `test_material.py`, `test_compare.py`, `test_platform.py`, `test_docx.py`, `test_srt.py`, `test_page.py`, `test_cli.py` | single functions and commands on small made-up input |
| `tests/test_edit.py` | the server of `tlab edit`: that it gives nothing to a request without its key, from another host name or from another website, and what it saves and makes |
| `tests/test_finder.py` | the menu item: that macOS can read it, that it goes in and out without a trace, and that it leaves somebody else's alone |
| `tests/test_uninstall.py` | that nothing goes without a yes, and that models, tools and menu items of others stay |
| `tests/test_golden.py` | the commands on a copy of the stored demo job, and the scoring against `demo/results.json` |
| `tests/test_docs.py` | links and pictures in every page, every `tlab` command and option in the docs, the result tables in the README, `docs/demo.md` and `docs/choosing-the-models.md`, and most numbers in the text around them |
| `tests/test_hygiene.py` | the hygiene script itself |
| `tests/test_lab_data.py` | the two demo pages are what `tools/build_lab_data.py` builds |

The golden tests compare printed output byte for byte. The voice models give floating point results that can differ between processors and library versions, so `speakers` is checked differently: it learns the voices from stretches marked in the answer key, and at least 98% of the words must get the same speaker as in the stored `speakers.json`, which `tlab asr` made without any marks. `acoustics` must read 0 inside the silence planted in the demo call.

## Hygiene

`tools/hygiene.py` looks at every file git tracks or would track. It reports dashes and dot dividers, headings in capitals, comments and docstrings, paths into a home folder or a drive, strings that look like keys, files over 12 MB, symbolic links and pictures or films under `docs/` that no page uses. In `lab/data.js`, which is generated, it looks only for paths and keys.

## The page in a browser

The tests check what the server of `tlab edit` answers and saves, but not the buttons. After a change to the page, run this as well:

```
node tools/try_page.cjs
```

It opens the page on a copy of the demo job in Chromium and in WebKit, the engine of Safari, without sound. It goes through the work from the first mark to the finished files, looks at the page on two narrow screens, and stops the server the way Ctrl-C does. WebKit complains about the style of every select box, its own included, so that one message does not count. The script needs [Playwright](https://playwright.dev) with both engines, and ffmpeg. `PLAYWRIGHT` and `PYTHON` can name the ones to use.

## Rewriting the golden files

When the output of a command is meant to change:

```
python tests/update_golden.py
```

Read the difference in `tests/golden/` before you keep it.

## What is not tested

The model runs: `tlab asr`, and the transcribing and scoring inside `tlab score`. They need an Apple Silicon Mac and several gigabytes of model weights, which the test machine does not have. The tests use the passes and scores stored in `demo/job/work/` instead. Of the two commands they check what surrounds the models: which passes run for a language, how confidences and times are put on words, that both stop with a clear message without the model libraries, and that `score` refuses a clip that is too long. A change to `asr.py`, `models.py` or `score.py` has to be tried by hand on a Mac, and [`bench/`](../bench/README.md) runs the same functions on real calls.
