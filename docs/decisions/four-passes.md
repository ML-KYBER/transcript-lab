# Four passes with four models

## Context

One recogniser gives a text without saying where it is wrong. Its own confidence does not catch everything, above all words it invents or drops.

## Decision

Transcribe with four models from four makers: Cohere Transcribe 2.0, Parakeet v3, Whisper large-v3 and Qwen3-ASR 1.7B. Read agreement as evidence and disagreement as the place to listen. Until version 1.2 the four were two versions of Parakeet and two of Whisper.

Cohere Transcribe does not know Danish. There Whisper writes the draft, and Edda, a Whisper that was trained further on Danish speech, takes the free place. Edda makes fewer mistakes than Whisper on Danish that is read aloud. But in free speech it leaves out most full stops and capitals, and it stumbles over English business words, so its text is hard to work from. As a critic it is the best there is: a Danish place is on the list when Edda heard something else.

## Consequence

A job takes about four times the model work, and the errors the passes share stay hidden. In return, attention goes to the places in doubt. Fewer errors are shared than with two pairs of relatives, and [the benchmark](../choosing-the-models.md) says how many. In Danish two of the four are relatives. A language that neither Cohere Transcribe nor Edda knows has three passes. Who only needs a quick draft can stop after the first model, with `--quick`, and add the others later.
