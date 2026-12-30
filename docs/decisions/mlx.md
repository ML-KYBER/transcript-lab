# MLX for the model steps

## Context

The recording should not have to leave the machine, and four models have to run in reasonable time.

## Decision

Run Cohere Transcribe and Qwen3-ASR through mlx-audio, Parakeet through parakeet-mlx and Whisper through mlx-whisper, as optional dependencies under `mlx`.

## Consequence

`asr` and `score` need an Apple Silicon Mac. All other commands work anywhere from a stored work folder. mlx-audio is held at one version, because the word confidences and the scores call functions inside it that may change without notice. The two models it runs are held at one version each as well (`VERSIONS` in `models.py`): it would run Python code from Qwen's folder if there were any, and at that version there is none.
