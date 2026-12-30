# Limits

## What it needs

- Python 3.12 to 3.15, which uv gets by itself, and ffmpeg for the two model steps.
- `tlab asr` and `tlab score` run the models with MLX and need an Apple Silicon Mac.
- Every other command runs without MLX, on a work folder that already holds the passes.
- Just under 11 GB of disk space for the four models, about 6.5 GB of free memory, and a connection to download the models on first use.

## Speed

An hour of audio takes about twelve minutes on an Apple M4 Pro with 24 GB of memory. The demo call of 6.1 minutes took 73 seconds of model time (`demo/results.json`), and the 63.5 minutes of the benchmark took 729 seconds (`bench/results.json`). Other machines will differ.

Memory grows little with the length of a recording, because every model works through it in pieces. `tlab asr` used 6.0 GB at most on the demo call, and 6.4 GB on the stretches of the benchmark joined into one recording of an hour.

## Languages

`--lang` goes to every model except Parakeet, which finds the language itself. Cohere Transcribe knows 14: Arabic, Chinese, Dutch, English, French, German, Greek, Italian, Japanese, Korean, Polish, Portuguese, Spanish and Vietnamese. For any other language it is left out and you get three passes. Which languages the other models handle, and how well, is stated by their makers. The tool compares word by word, so it does not suit a language written without spaces, such as Chinese or Japanese. The text normaliser is written with English in mind. Its spelling map, the way it reads `%` and the way it reads numbers in words are English, and it drops "er" and "um" as fillers, which are ordinary words in Danish and German: in those languages the passes can differ over them without `compare` or `verify` saying so. `tlab docx --title` writes an English heading.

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
