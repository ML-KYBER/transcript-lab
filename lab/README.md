# The lab

One static page that shows the demo job: the call, the four passes, their disagreements, the speakers, the finished transcript, the platform transcript and the planted traps.

Open `lab/index.html` in a browser, straight from disk, or serve the repository root with any static server and go to `/lab/`.
It loads nothing from the network. It plays `demo/call/lumavik-q3-2026.mp3`, so keep the `demo/` folder beside it.

`data.js` is generated. After any change in `demo/`, run `python tools/build_lab_data.py` from the repository root.
`tests/test_lab_data.py` fails when `data.js` is stale.
The test card switch reveals the answer key. It is off when the page opens.
