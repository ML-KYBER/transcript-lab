# Limits

## What it needs

- Python 3.12 to 3.15, which uv gets by itself, and ffmpeg.
- `tlab asr`, `tlab score` and `tlab speakers` without marked stretches run models with MLX, and need an Apple Silicon Mac.
- Every other command runs without MLX, on a work folder that already holds the passes.
- Just under 11 GB of disk space for the four models and the speakers, or about 3 GB with `--quick`. Danish needs one more model of 3 GB in the place of another. The models are downloaded on first use, and `tlab uninstall` removes them.
- About 7 GB of free memory, or 5 GB with `--quick`.

## Speed

On an Apple M4 Pro, a call of 61 minutes took 10.8 minutes:

| Step | Seconds |
|---|---:|
| Cohere Transcribe 2.0 | 115 |
| Parakeet v3 | 44 |
| Whisper large-v3 | 287 |
| Qwen3-ASR 1.7B | 192 |
| The speakers | 10 |

With `--quick` it took 2.1 minutes. `tlab asr` keeps the Mac awake while it works. With the lid closed and no screen connected it sleeps all the same, and the work waits until it wakes up.

Memory grows little with the length of a recording, because every model works through it in pieces.

## Languages

`--lang` goes to every model except Parakeet, which finds the language itself. Cohere Transcribe knows 14: Arabic, Chinese, Dutch, English, French, German, Greek, Italian, Japanese, Korean, Polish, Portuguese, Spanish and Vietnamese. In any other language Whisper writes the draft. For Danish a model of its own, Edda, checks it, and for the rest you get three passes. Which languages the other models handle, and how well, is stated by their makers.

English is measured on real calls and Danish on sentences read aloud, see [choosing the models](choosing-the-models.md). For the other languages nothing was measured here.

The tool compares word by word, so it does not suit a language written without spaces, such as Chinese or Japanese. Numbers in words are read in English and Danish only. "er" and "um" are dropped as fillers, but they are ordinary words in Danish and German: the passes can differ over them without a mark. `tlab docx --title` writes an English heading.

## Speakers

- **Eight voices** at most in any four minutes. A call may have more in all.
- **Voices that sound alike** can end up under one name, and one person on two phone lines under two. You see that in the draft, and `tlab speakers --speaker` puts it right.
- **Short answers** at the change of a turn are where most mistakes are: a "Thank you" goes to the wrong side.
- The tool does not know who anybody is. You give the names.

## What it cannot do

- **People talking at once.** The passes usually keep one voice and lose or mix the other. The marks for another voice show where to look.
- **Gated or lost audio.** Where a noise gate or a dropout left digital silence, no model can recover the word, and a confident score there means little.
- **Mistakes all passes share.** A mark only comes from a difference. On [real calls](choosing-the-models.md#four-together) about one word in a hundred was wrong without any mark. Names are the ones that matter: check them against the company's own material.
- **The speaker's slips.** The models often put a slip right, all of them the same way: "in recent month" becomes "in recent months". If the exact slip matters, listen.
- **Long clips in `score`.** A clip may last 30 seconds at most.
- **Punctuation and paragraphs.** No step checks them.

## Somebody has to finish the job

The tool does not produce a finished transcript. Somebody settles the marks, reads the text and answers for it. In the demo that work was done by a language model that followed the manual, see [the demo](demo.md).

## The demo is easier than real life

The demo call is synthetic: invented people, synthetic voices, and faults planted on purpose with an answer key. A real call has people talking over each other, unclear speech and worse lines. Results on the demo say nothing about accuracy on your recordings. In [15 minutes of a real call](demo.md#a-real-call) the finished text still had 38 errors in 1,721 words.
