# MLX for the model steps

## Context

The recording should not have to leave the machine, and four models have to run in reasonable time.

## Decision

Run Parakeet through parakeet-mlx and Whisper through mlx-whisper, as optional dependencies under `mlx`.

## Consequence

`asr` and `score` need an Apple Silicon Mac. All other commands work anywhere from a stored work folder.
