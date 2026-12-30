# The lab

Two static pages with the demo call, and nothing behind them:

- `edit.html` is the page of `tlab edit`: settle the doubtful places yourself. Nothing is saved.
- `index.html` shows the finished job: the call, the four passes, their disagreements, the speakers, the finished transcript, the platform transcript and the planted traps.

Both are [on the web](https://ml-kyber.github.io/transcript-lab/lab/edit.html). `index.html` also opens straight from disk. For `edit.html`, serve the repository root with any static server, such as `python3 -m http.server`, and go to `/lab/edit.html`.

They load nothing from other hosts. They play `demo/call/lumavik-q3-2026.mp3`, so keep the `demo/` folder beside them.

`edit.html`, `data.json` and `data.js` are generated. After any change in `demo/` or in the page of `tlab edit`, run `python tools/build_lab_data.py` from the repository root. `tests/test_lab_data.py` fails when one of them is stale.

On `index.html` the test card switch reveals the answer key. It is off when the page opens.
