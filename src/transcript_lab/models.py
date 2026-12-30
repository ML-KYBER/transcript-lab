import re

import numpy as np

from .passes import ORDER, SR, WITHOUT_COHERE

MODELS = {
    "co2": "mlx-community/cohere-transcribe-2.0-8bit",
    "ed2": "danish-foundation-models/edda-v0.2-large",
    "pk3": "mlx-community/parakeet-tdt-0.6b-v3",
    "wv3": "mlx-community/whisper-large-v3-mlx",
    "qw3": "mlx-community/Qwen3-ASR-1.7B-8bit",
}
VERSIONS = {
    "mlx-community/cohere-transcribe-2.0-8bit": "062c60e1cbad7fdb2591235b569fb8ba6b709f8b",
    "mlx-community/Qwen3-ASR-1.7B-8bit": "a8379a2e2f9e313c9292cdf1af4055ab56d50d55",
    "danish-foundation-models/edda-v0.2-large": "796bf033ce51d03bfe793844fa3412e72997b826",
    "mlx-community/Nemotron-3-Diarization": "59ed2dbfc1346dcea9d423c71306a3a2499c568f",
    "aufklarer/SpeechBrain-ECAPA-VoxCeleb-20M-MLX": "e749e6e08557f4a3ceb6ce3bf6f0b79efe592a77",
}
OPENING = "Goddag, og velkommen til. Her er vores resultater for året, og bagefter er der tid til spørgsmål. Tak."
EDDA = {"return_timestamps": False, "condition_on_previous_text": False, "initial_prompt": OPENING}
COHERE_LANGUAGES = {"ar", "de", "el", "en", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt", "vi", "zh"}


def for_language(lang):
    return ORDER if lang in COHERE_LANGUAGES else [n for n in WITHOUT_COHERE if n != "ed2" or lang == "da"]


def load_audio_model(repo):
    from mlx_audio.stt import load
    return load(repo, revision=VERSIONS[repo])


def cut(audio, start, end):
    return audio[int(start * SR):int(end * SR)]


def parakeet_hears(model, clip):
    import mlx.core as mx
    from parakeet_mlx.audio import get_logmel
    return model.generate(get_logmel(mx.array(clip), model.preprocessor_config))[0]


def logprobs(logits, before, ids):
    import mlx.core as mx
    x = logits[0, before - 1:before - 1 + len(ids)].astype(mx.float32)
    rows = x - mx.logsumexp(x, axis=-1, keepdims=True)
    return np.array(rows[mx.arange(len(ids)), mx.array(ids)])


def cohere_reads(model, clip, lang, text):
    import mlx.core as mx
    features, lengths = model._frontend([mx.array(clip)])
    features = features.astype(model.model["encoder"].subsampler.layers[0].weight.dtype)
    encoded, valid, _ = model.encode(features, lengths)
    start, tokens = model.prompt_tokens(lang), model._tokenizer.encode(text, add_special_tokens=False)
    logits = model.decode(mx.array([start + tokens.ids]), model.model["decoder"].proj(encoded), valid, model.make_cache())
    return tokens.offsets, logprobs(logits, len(start), tokens.ids)


def qwen_reads(model, clip, lang, prompt, texts):
    import mlx.core as mx
    features, mask, size = model._preprocess_audio(clip)
    start = model._build_prompt(size, lang, prompt)
    heard = model._build_inputs_embeds(start, model.get_audio_features(features, mask))
    end = model._tokenizer.convert_tokens_to_ids("<|im_end|>")
    for text in texts:
        tokens = model._tokenizer(text, return_offsets_mapping=True)
        ids = tokens["input_ids"] + [end]
        said = model.model.embed_tokens(mx.array([ids])).astype(heard.dtype)
        logits = model._forward_with_embeds(mx.concatenate([heard, said], axis=1))
        yield tokens["offset_mapping"], logprobs(logits, start.shape[1], ids)


def words_of(text, offsets, lps):
    out = []
    for m in re.finditer(r"\S+", text):
        inside = [lp for (a, b), lp in zip(offsets, lps, strict=False) if a < m.end() and b > m.start()]
        out.append({"w": m.group(), "p": round(float(np.exp(min(inside, default=0))), 4)})
    return out
