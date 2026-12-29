import argparse
import json
import os
import sys
import tempfile
import wave

import numpy as np

from .passes import SR, inside, read_wav, require_mlx, window

WHISPER = {"wv3": "mlx-community/whisper-large-v3-mlx", "wtu": "mlx-community/whisper-large-v3-turbo"}
PARAKEET = {"pk2": "mlx-community/parakeet-tdt-0.6b-v2", "pk3": "mlx-community/parakeet-tdt-0.6b-v3"}


def span_of(j):
    return window(j["span"]) if "span" in j else (j["start"], j["end"])


def whisper_pass(repo, audio, jobs, lang, res, free):
    import mlx.core as mx
    import mlx_whisper
    from mlx_whisper.audio import N_FRAMES, N_SAMPLES, log_mel_spectrogram, pad_or_trim
    from mlx_whisper.tokenizer import get_tokenizer
    from mlx_whisper.transcribe import ModelHolder
    model = ModelHolder.get_model(repo, mx.float16)
    tok = get_tokenizer(model.is_multilingual, num_languages=model.num_languages, language=lang, task="transcribe")
    name = [k for k, v in WHISPER.items() if v == repo][0]
    for j in jobs:
        s0, s1 = span_of(j)
        seg = audio[int(s0 * SR):int(s1 * SR)]
        mel = pad_or_trim(log_mel_spectrogram(seg, n_mels=model.dims.n_mels, padding=N_SAMPLES), N_FRAMES, axis=-2)
        feats = model.embed_audio(mel.astype(mx.float16)[None])
        prefix = ([tok.sot_prev] + tok.encode(" " + j["prompt"].strip())[-200:]) if j.get("prompt") else []
        prefix += list(tok.sot_sequence_including_notimestamps)
        r = res[j["id"]]
        if free:
            d = mlx_whisper.transcribe(seg, path_or_hf_repo=repo, language=lang, condition_on_previous_text=False,
                                       initial_prompt=j.get("prompt") or None, temperature=0.0)
            r["free"][name] = d["text"].strip()
        sc = []
        for c in j.get("candidates", []):
            ct = tok.encode(" " + c.strip()) + [tok.eot]
            logits = model.logits(mx.array([prefix + ct]), feats)[0].astype(mx.float32)
            lp = np.array(logits - mx.logsumexp(logits, axis=-1, keepdims=True))
            idx = np.arange(len(prefix) - 1, len(prefix) - 1 + len(ct))
            sc.append((round(float(lp[idx, ct].sum()), 2), c))
        r["scores"][name] = sorted(sc, reverse=True)


def parakeet_pass(repo, audio, jobs, res, name):
    from parakeet_mlx import from_pretrained
    m = from_pretrained(repo)
    with tempfile.TemporaryDirectory() as tmp:
        fn = os.path.join(tmp, "clip.wav")
        for j in jobs:
            s0, s1 = span_of(j)
            with wave.open(fn, "w") as o:
                o.setnchannels(1)
                o.setsampwidth(2)
                o.setframerate(SR)
                o.writeframes((audio[int(s0 * SR):int(s1 * SR)] * 32768).astype(np.int16).tobytes())
            r = m.transcribe(fn)
            low = [f"{t.text.strip()}({t.confidence:.2f})" for s in r.sentences for t in s.tokens if t.confidence < 0.9]
            res[j["id"]]["free"][name] = r.text.strip() + (f"   [low: {' '.join(low)}]" if low else "")


def report(jobs, res):
    for j in jobs:
        r = res[j["id"]]
        print(f"== {j['id']} {r['span'][0]:.1f}-{r['span'][1]:.1f} s")
        for n, t in r["free"].items():
            print(f"   free {n}: {t}")
        for n, sc in r["scores"].items():
            for k, (lp, c) in enumerate(sc):
                print(f"   {'score ' + n if k == 0 else ' ' * 9}: {lp:8.2f}  {c}")


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="For each disputed clip: the free transcription by all four "
                                 "models, then the log-likelihood of each candidate wording under both Whisper "
                                 "models. Higher wins; a gap under about 1.5 is a close call.")
    ap.add_argument("work")
    ap.add_argument("jobs", help='JSON list: {"id", "span": "mm:ss.s-mm:ss.s", "prompt": "...", "candidates": [...]}')
    ap.add_argument("--lang", default="en")
    ap.add_argument("--no-free", action="store_true", help="skip the free transcriptions, score the candidates only")
    a = ap.parse_args(argv)
    require_mlx()
    jobs = json.load(open(a.jobs, encoding="utf8"))
    audio = read_wav(a.work)
    for j in jobs:
        if "id" not in j or not ("span" in j or ("start" in j and "end" in j)):
            sys.exit(f"every job needs an id and a span: {json.dumps(j, ensure_ascii=False)[:80]}")
        s0, s1 = inside(span_of(j), len(audio) / SR, f"{j['id']}: ")
        if s1 - s0 > 30:
            sys.exit(f"{j['id']}: the clip is {s1 - s0:.0f} s long, and Whisper scores 30 s at most")
    if len({j["id"] for j in jobs}) < len(jobs):
        sys.exit("two jobs have the same id")
    res = {j["id"]: {"span": span_of(j), "free": {}, "scores": {}} for j in jobs}
    for repo in WHISPER.values():
        whisper_pass(repo, audio, jobs, a.lang, res, not a.no_free)
    if not a.no_free:
        for name, repo in PARAKEET.items():
            if name == "pk2" and a.lang != "en":
                continue
            parakeet_pass(repo, audio, jobs, res, name)
    report(jobs, res)
    out = os.path.join(a.work, "scores_" + os.path.splitext(os.path.basename(a.jobs))[0] + ".json")
    json.dump(res, open(out, "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
