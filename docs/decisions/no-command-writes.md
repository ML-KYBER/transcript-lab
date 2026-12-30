# No command writes the final text

## Context

The passes disagree for reasons a vote does not settle: a shared misspelling, a gated syllable, a self-correction that clean verbatim removes.

## Decision

No command writes `final.txt`. The tool lists disputes, scores candidates and checks the text afterwards. `asr` leaves a `draft.txt`, the first pass as it came, as a place to start.

## Consequence

A job needs an operator and their time. Every word in the result is one the operator chose, and `verify` asks for a reason where it departs from the passes.
