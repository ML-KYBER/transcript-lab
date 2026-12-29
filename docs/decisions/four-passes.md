# Four passes from two model families

## Context

One recogniser gives a text without saying where it is wrong. Its own confidence does not catch everything, above all words it invents or drops.

## Decision

Transcribe with Parakeet v2 and v3 and with Whisper large-v3 and turbo. Read agreement as evidence and disagreement as the place to listen.

## Consequence

A job takes about four times the model work, and the errors the passes share stay hidden. In return, attention goes to the places in doubt. Languages other than English have three passes.
