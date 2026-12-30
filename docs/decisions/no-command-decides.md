# No command decides what was said

## Context

The passes disagree for reasons a vote does not settle: a shared misspelling, a gated syllable, a self-correction that clean verbatim removes.

## Decision

The tool makes a draft, marks the doubtful places and checks the text afterwards. It never settles a place by itself. `tlab edit` writes `final.txt`, but only with what was chosen on its page. `tlab asr` leaves `final.txt` alone.

## Consequence

A job needs somebody who decides, a person or an AI, and their time. Every place in doubt was settled by them, and `verify` asks for a reason where the text departs from the passes.
