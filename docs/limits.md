# Limits

## What it needs

- Python 3.12 or later, and ffmpeg on the PATH.
- `tlab asr` and `tlab score` run the models with MLX and need an Apple Silicon Mac.
- Every other command runs without MLX, on a work folder that already holds the passes.
- Disk space and a connection for the model downloads on first use.

## Speed

Times depend on the machine. Two measurements:

- About 12 minutes per hour of audio for `tlab asr`, measured by the maker of Transcript Lab on an Apple M4 Pro with 24 GB. The recordings behind that figure are not part of this repository.
- The demo call, 6.1 minutes: about 5 seconds for each Parakeet pass, 33 for Whisper large-v3 and 20 for turbo, about a minute in all with model loading. These are the `secs` fields of `demo/work/pass_*.json`.

## Languages

`--lang` goes to Whisper. Parakeet v2 is English only, so any other language gets three passes. Which languages Parakeet v3 and Whisper handle, and how well, is stated by their makers. The text normaliser is written with English in mind: its spelling map and the way it reads `%` are English, and `tlab docx --title` writes an English heading.

## Speakers

There is no automatic diarisation. You name the speakers and give each a stretch that is certainly theirs. A speaker you leave out is given to one of the others. Voices that sound alike, short turns and narrow phone lines make labels less certain.

## What it cannot do

- **Overlapping speech.** The passes usually keep one voice and lose or mix the other. The interjection list shows where to look.
- **Gated or lost audio.** Where a noise gate or a dropout left digital silence, no model can recover the word, and a confident score there means little.
- **Names all passes misspell.** Agreement hides them. Check names against the company's own material.
- **Errors all passes share.** `compare` only shows disagreement.
- **Long clips in `score`.** The candidate scoring covers 30 seconds of audio at most.
- **Punctuation and paragraphs.** No step checks them.

## An operator is part of the design

The tool does not produce a finished transcript. A person picks the seed stretches, reads the disputes, writes `final.txt` and takes responsibility for it.

## The demo is easier than real life

The demo call is synthetic: invented people, synthetic voices, and faults planted on purpose with an answer key. A real call has people talking over each other, unclear speech and worse lines. Results on the demo say nothing about accuracy on your recordings.
