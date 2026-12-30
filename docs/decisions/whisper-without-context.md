# Whisper without previous text

## Context

When each window is conditioned on the text before it, Whisper can repeat itself and invent names (see [gotchas](../gotchas.md)).

## Decision

Run Whisper with `condition_on_previous_text=False`, in `asr` and in the free transcriptions of `score`.

## Consequence

Each window stands alone. A `--prompt` of names and terms only reaches the first 30 seconds of the Whisper pass. The Qwen pass has the names all through the call, and every name is still checked against the company's material.
