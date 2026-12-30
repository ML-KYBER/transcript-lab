# Contributing

## Set up

You need Python 3.12 to 3.15, ffmpeg and [uv](https://docs.astral.sh/uv/).

```
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```

On an Apple Silicon Mac, add the model libraries:

```
uv pip install -e ".[mlx]"
```

Most work needs no models: the stored work folder in `demo/job/work/` is enough for every command except `asr`, `score` and `speakers` without marked stretches.

## Run the checks

```
tools/check.sh
```

is the one command. The two main checks on their own are `ruff check .` and `pytest`. See [testing](docs/testing.md).

## Figures and films

They are drawn from the files in `demo/`, so run these after the demo has changed:

```
python demo/score.py
python tools/build_lab_data.py
python tools/figures.py
node tools/films/films.js all
```

`figures.py` needs the `figures` extra (`uv pip install -e ".[figures]"`). The films need Node, Playwright with Chromium, ffmpeg and img2webp. If Playwright is installed elsewhere, give its folder in the variable `PLAYWRIGHT`.

## Style

Code:

- No comments and no docstrings, in any language. Names, argparse help strings and the docs carry the explanation.
- Python 3.12, `ruff check .` clean, lines up to 140 characters.

Text:

- Plain, short sentences in British spelling.
- Sentence case in headings and labels, never all capitals.
- No em dashes, no middle dots as dividers, no numbered prefixes on headings or items, no emoji, no badges, no exclamation marks, no sales talk.
- Every number comes from a file or a script in the repository, and the text says which.

Web pages:

- No framework, no bundler, nothing loaded from other hosts, no tracking.
- Usable down to 320 px wide and by keyboard, in light and dark, with reduced motion respected.

## What fits

- Fixes, with a test that fails without them.
- Gotchas you can show on a recording you may share, or on made-up input.
- Small improvements to the steps that exist.

Open an issue before anything larger, such as a new model, a new dependency or a new command. A new model needs its numbers from [the benchmark](bench/README.md). The [decisions](docs/decisions/README.md) explain why things are as they are.

Never add a real recording or transcript, or anything that names a real person or company that was on one. Demo material is invented.

For security matters see [the security policy](.github/SECURITY.md).
