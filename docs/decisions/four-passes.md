# Four passes with four models

## Context

One recogniser gives a text without saying where it is wrong. Its own confidence does not catch everything, above all words it invents or drops.

## Decision

Transcribe with four models from four makers: Cohere Transcribe 2.0, Parakeet v3, Whisper large-v3 and Qwen3-ASR 1.7B. Read agreement as evidence and disagreement as the place to listen. Until version 1.2 the four were two versions of Parakeet and two of Whisper.

## Consequence

A job takes about four times the model work, and the errors the passes share stay hidden. In return, attention goes to the places in doubt. Fewer errors are shared than with two pairs of relatives, and [the benchmark](../choosing-the-models.md) says how many. A language that Cohere Transcribe does not know has three passes.
