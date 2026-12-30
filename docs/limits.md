# Limits

## What it needs

- Python 3.12 to 3.15, which uv gets by itself, and ffmpeg for the two model steps.
- `tlab asr` and `tlab score` run the models with MLX and need an Apple Silicon Mac.
- Every other command runs without MLX, on a work folder that already holds the passes.
- Just under 10 GB of disk space for the four models, and a connection to download them on first use.

## Speed

The demo call lasts 6.1 minutes. The four passes took 63 seconds of model time on an Apple M4 Pro with 24 GB of memory, which would be about ten minutes per hour of audio. The seconds of each pass are the `secs` fields of `demo/job/work/pass_*.json`, added up in `demo/results.json`. Other machines will differ.

## Languages

`--lang` goes to Whisper. Parakeet v2 is English only, so any other language gets three passes. Which languages Parakeet v3 and Whisper handle, and how well, is stated by their makers. The text normaliser is written with English in mind. Its spelling map and the way it reads `%` are English, and it drops "er" and "um" as fillers, which are ordinary words in Danish and German: in those languages the passes can differ over them without `compare` or `verify` saying so. `tlab docx --title` writes an English heading.

## Speakers

There is no automatic diarisation. You name the speakers and give each a stretch that is certainly theirs. A speaker you leave out is given to one of the others. Voices that sound alike, short turns and narrow phone lines make labels less certain.

## What it cannot do

- **Overlapping speech.** The passes usually keep one voice and lose or mix the other. The interjection list shows where to look.
- **Gated or lost audio.** Where a noise gate or a dropout left digital silence, no model can recover the word, and a confident score there means little.
- **Names all passes misspell.** Agreement hides them. Check names against the company's own material.
- **Errors all passes share.** `compare` only shows disagreement.
- **Long clips in `score`.** A clip may last 30 seconds at most.
- **Punctuation and paragraphs.** No step checks them.

## An operator is part of the design

The tool does not produce a finished transcript. Somebody picks the seed stretches, reads the disputes, writes `final.txt` and answers for it. In the demo that work was done by a language model that followed the manual, see [the demo](demo.md).

## The demo is easier than real life

The demo call is synthetic: invented people, synthetic voices, and faults planted on purpose with an answer key. A real call has people talking over each other, unclear speech and worse lines. Results on the demo say nothing about accuracy on your recordings.
