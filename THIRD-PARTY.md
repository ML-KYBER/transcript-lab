# Third-party models, libraries and tools

This repository contains its own code and the demo material. It does not contain the models, libraries or tools below: they are installed or downloaded by you. Each licence was looked up at the address shown, on 29 December 2026. Read the licence itself before you rely on it.

## Models, downloaded on first use

| Model | Licence | Checked at |
|---|---|---|
| `mlx-community/parakeet-tdt-0.6b-v2` | CC BY 4.0 | https://huggingface.co/api/models/mlx-community/parakeet-tdt-0.6b-v2 |
| its original, `nvidia/parakeet-tdt-0.6b-v2` | CC BY 4.0 | https://huggingface.co/api/models/nvidia/parakeet-tdt-0.6b-v2 |
| `mlx-community/parakeet-tdt-0.6b-v3` | CC BY 4.0 | https://huggingface.co/api/models/mlx-community/parakeet-tdt-0.6b-v3 |
| its original, `nvidia/parakeet-tdt-0.6b-v3` | CC BY 4.0 | https://huggingface.co/api/models/nvidia/parakeet-tdt-0.6b-v3 |
| `mlx-community/whisper-large-v3-mlx` | MIT | https://huggingface.co/api/models/mlx-community/whisper-large-v3-mlx |
| `mlx-community/whisper-large-v3-turbo` | not confirmed: its model card names no licence | https://huggingface.co/api/models/mlx-community/whisper-large-v3-turbo |
| original `openai/whisper-large-v3` | Apache-2.0 on the model card | https://huggingface.co/api/models/openai/whisper-large-v3 |
| original `openai/whisper-large-v3-turbo` | MIT | https://huggingface.co/api/models/openai/whisper-large-v3-turbo |
| Whisper code, `openai/whisper` | MIT | https://api.github.com/repos/openai/whisper/license |

CC BY 4.0 asks for attribution when you share the material it covers. The Parakeet models are by NVIDIA.

## Libraries

| Library | Used for | Licence | Checked at |
|---|---|---|---|
| parakeet-mlx | running Parakeet | Apache-2.0 | https://pypi.org/pypi/parakeet-mlx/json |
| mlx-whisper | running Whisper | MIT | https://pypi.org/pypi/mlx-whisper/json |
| mlx | arrays on Apple Silicon | MIT | https://pypi.org/pypi/mlx/json |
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
