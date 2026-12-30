# One normaliser for every comparison

## Context

Models differ in case, punctuation, fillers and notation. Compared raw, those differences would bury the real ones.

## Decision

Send every comparison through `passes.norm`: `compare`, `verify` and the timing in `docx`. `compare` and `verify` also read numbers in words as digits.

## Consequence

The steps agree on what counts as the same word. A difference that the normaliser removes, such as a comma or a `$` sign, is never reported, so you check those by eye. The rules lean towards English.
