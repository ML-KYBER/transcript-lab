# Third-party models, libraries and tools

This repository contains its own code and the demo material. It does not contain the models, libraries or tools below: they are installed or downloaded by you. Each licence was looked up at the address shown, on 29 and 30 December 2026. Read the licence itself before you rely on it.

## Models, downloaded on first use

| Model | Licence | Checked at |
|---|---|---|
| `mlx-community/cohere-transcribe-2.0-8bit` | Apache-2.0 | https://huggingface.co/api/models/mlx-community/cohere-transcribe-2.0-8bit |
| its original, `CohereLabs/cohere-transcribe-2.0` | Apache-2.0 | https://huggingface.co/api/models/CohereLabs/cohere-transcribe-2.0 |
| `mlx-community/parakeet-tdt-0.6b-v3` | CC BY 4.0 | https://huggingface.co/api/models/mlx-community/parakeet-tdt-0.6b-v3 |
| its original, `nvidia/parakeet-tdt-0.6b-v3` | CC BY 4.0 | https://huggingface.co/api/models/nvidia/parakeet-tdt-0.6b-v3 |
| `mlx-community/whisper-large-v3-mlx` | MIT | https://huggingface.co/api/models/mlx-community/whisper-large-v3-mlx |
| its original, `openai/whisper-large-v3` | Apache-2.0 on the model card | https://huggingface.co/api/models/openai/whisper-large-v3 |
| Whisper code, `openai/whisper` | MIT | https://api.github.com/repos/openai/whisper/license |
| `mlx-community/Qwen3-ASR-1.7B-8bit` | Apache-2.0 | https://huggingface.co/api/models/mlx-community/Qwen3-ASR-1.7B-8bit |
| its original, `Qwen/Qwen3-ASR-1.7B` | Apache-2.0 | https://huggingface.co/api/models/Qwen/Qwen3-ASR-1.7B |
| `danish-foundation-models/edda-v0.2-large`, for Danish | Apache-2.0 | https://huggingface.co/api/models/danish-foundation-models/edda-v0.2-large |
| `mlx-community/Nemotron-3-Diarization`, for the speakers | OpenMDW-1.1 | https://huggingface.co/api/models/mlx-community/Nemotron-3-Diarization |
| its original, `nvidia/Nemotron-3-Diarization` | OpenMDW-1.1 | https://huggingface.co/api/models/nvidia/Nemotron-3-Diarization |
| `aufklarer/SpeechBrain-ECAPA-VoxCeleb-20M-MLX`, for the speakers | Apache-2.0 | https://huggingface.co/api/models/aufklarer/SpeechBrain-ECAPA-VoxCeleb-20M-MLX |
| its original, `speechbrain/spkrec-ecapa-voxceleb` | Apache-2.0 | https://huggingface.co/api/models/speechbrain/spkrec-ecapa-voxceleb |

CC BY 4.0 asks for attribution when you share the material it covers. The Parakeet models are by NVIDIA.

## Used only by the benchmark

[`bench/`](bench/README.md) compares the models with three others and downloads real earnings calls and Danish sentences read aloud. None of it is in this repository, and you need none of it to use the tool.

| Part | Licence | Checked at |
|---|---|---|
| Earnings-22, recordings and transcripts of earnings calls, by Rev | CC BY-SA 4.0 | https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings22/README.md |
| Earnings-22 cleaned, six of those calls with their text corrected by hand, by Artificial Analysis | Apache-2.0 on its page. The calls and the text it corrects are Rev's | https://huggingface.co/api/datasets/ArtificialAnalysis/Earnings22-Cleaned-AA |
| FLEURS, sentences read aloud, by Google | CC BY 4.0 | https://huggingface.co/api/datasets/google/fleurs |
| `mlx-community/parakeet-tdt-0.6b-v2` | CC BY 4.0 | https://huggingface.co/api/models/mlx-community/parakeet-tdt-0.6b-v2 |
| `selcukkubur/parakeet-ultra-mlx`, from `moondream/parakeet-ultra` | CC BY 4.0 | https://huggingface.co/api/models/selcukkubur/parakeet-ultra-mlx |
| `mlx-community/whisper-large-v3-turbo` | not confirmed: its model card names no licence | https://huggingface.co/api/models/mlx-community/whisper-large-v3-turbo |

## Libraries

| Library | Used for | Licence | Checked at |
|---|---|---|---|
| mlx-audio | running Cohere Transcribe, Edda, Qwen3-ASR and the models for the speakers | MIT | https://pypi.org/pypi/mlx-audio/json |
| parakeet-mlx | running Parakeet | Apache-2.0 | https://pypi.org/pypi/parakeet-mlx/json |
| mlx-whisper | running Whisper | MIT | https://pypi.org/pypi/mlx-whisper/json |
| huggingface_hub | downloading the models and removing them | Apache-2.0 | https://pypi.org/pypi/huggingface-hub/json |
| transformers | Qwen's tokenizer, and the text normaliser of the benchmark | Apache-2.0 | https://pypi.org/pypi/transformers/json |
| mlx | arrays on Apple Silicon | MIT | https://pypi.org/pypi/mlx/json |
| pypdf | reading the names in a PDF | BSD-3-Clause | https://pypi.org/pypi/pypdf/json |
| numpy | arrays | BSD-3-Clause, with parts under 0BSD, MIT or CC0-1.0 as listed by the project | https://pypi.org/pypi/numpy/json |
| librosa | audio features and pitch | ISC | https://pypi.org/pypi/librosa/json |
| numba | speed inside librosa | BSD-2-Clause | https://api.github.com/repos/numba/numba/license |
| scikit-learn | Gaussian mixtures | BSD-3-Clause | https://pypi.org/pypi/scikit-learn/json |
| scipy | filters in the demo maker | BSD-3-Clause | https://api.github.com/repos/scipy/scipy/license |
| matplotlib | figures | Matplotlib licence, based on the Python Software Foundation licence | https://raw.githubusercontent.com/matplotlib/matplotlib/main/LICENSE/LICENSE |
| pytest | development | MIT | https://pypi.org/pypi/pytest/json |
| ruff | development | MIT | https://pypi.org/pypi/ruff/json |
| hatchling | building the package | MIT | https://pypi.org/pypi/hatchling/json |

These libraries bring dependencies of their own, under their own licences.

## External tool

ffmpeg converts the recording and is run as a separate program. It is licensed under LGPL 2.1 or later, and under GPL 2 or later when built with its GPL parts: https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/LICENSE.md

## Used only to make the demo recording

The voices of the demo call were synthesised with Kokoro-82M through kokoro-onnx, using the model files `kokoro-v1.0.onnx` and `voices-v1.0.bin` from that project's `model-files-v1.0` release. The voices are `bf_emma`, `bm_george`, `af_bella`, `am_michael` and `af_sarah`. You need none of this to use the tool.

| Part | Licence | Checked at |
|---|---|---|
| Kokoro-82M (`hexgrad/Kokoro-82M`) | Apache-2.0 | https://huggingface.co/api/models/hexgrad/Kokoro-82M |
| kokoro-onnx | MIT | https://api.github.com/repos/thewh1teagle/kokoro-onnx/license |
| espeak-ng and phonemizer, used by kokoro-onnx | GPL 3.0, as stated in the kokoro-onnx README | https://raw.githubusercontent.com/thewh1teagle/kokoro-onnx/main/README.md |

## The demo recording

The recording is synthetic speech: no person was recorded, and the company and the people in it are invented. The voices come from a model released under Apache-2.0, and the recording is published here under the repository's [MIT licence](LICENSE). This describes what was used. It is not legal advice.
