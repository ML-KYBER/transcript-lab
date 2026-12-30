import argparse
import json
import os
import sys

from .asr import language_of
from .models import EDDA, MODELS, cut, for_language, load_audio_model, logprobs, parakeet_hears, qwen_reads
from .passes import SR, inside, read_wav, require_mlx, window


def span_of(j):
    return window(j["span"]) if "span" in j else (j["start"], j["end"])


def first_pass(name, audio, jobs, lang, res):
    model, more = load_audio_model(MODELS[name]), EDDA if name == "ed2" else {}
    for j in jobs:
        res[j["id"]]["free"][name] = model.generate(cut(audio, *span_of(j)), language=lang, **more).text.strip()


def whisper_pass(repo, audio, jobs, lang, res, free):
    import mlx.core as mx
    import mlx_whisper
    from mlx_whisper.audio import N_FRAMES, N_SAMPLES, log_mel_spectrogram, pad_or_trim
    from mlx_whisper.tokenizer import get_tokenizer
    from mlx_whisper.transcribe import ModelHolder
    model = ModelHolder.get_model(repo, mx.float16)
    tok = get_tokenizer(model.is_multilingual, num_languages=model.num_languages, language=lang, task="transcribe")
    for j in jobs:
        seg = cut(audio, *span_of(j))
        mel = pad_or_trim(log_mel_spectrogram(seg, n_mels=model.dims.n_mels, padding=N_SAMPLES), N_FRAMES, axis=-2)
        feats = model.embed_audio(mel.astype(mx.float16)[None])
        prefix = ([tok.sot_prev] + tok.encode(" " + j["prompt"].strip())[-200:]) if j.get("prompt") else []
        prefix += list(tok.sot_sequence_including_notimestamps)
        r = res[j["id"]]
        if free:
            d = mlx_whisper.transcribe(seg, path_or_hf_repo=repo, language=lang, condition_on_previous_text=False,
                                       initial_prompt=j.get("prompt") or None, temperature=0.0)
            r["free"]["wv3"] = d["text"].strip()
        sc = []
        for c in j.get("candidates", []):
            ct = tok.encode(" " + c.strip()) + [tok.eot]
            lp = logprobs(model.logits(mx.array([prefix + ct]), feats), len(prefix), ct)
            sc.append((round(float(lp.sum()), 2), c))
        r["scores"]["wv3"] = sorted(sc, reverse=True)
    ModelHolder.model = None


def qwen_pass(repo, audio, jobs, lang, res, free):
    model = load_audio_model(repo)
    for j in jobs:
        seg, prompt, texts = cut(audio, *span_of(j)), j.get("prompt"), j.get("candidates", [])
        r = res[j["id"]]
        if free:
            r["free"]["qw3"] = model.generate(seg, language=lang, system_prompt=prompt, max_tokens=600).text.strip()
        reads = qwen_reads(model, seg, lang, prompt, [c.strip() for c in texts])
        r["scores"]["qw3"] = sorted([(round(float(lp.sum()), 2), c) for (_, lp), c in zip(reads, texts, strict=True)], reverse=True)


def parakeet_pass(repo, audio, jobs, res):
    from parakeet_mlx import from_pretrained
    model = from_pretrained(repo)
    for j in jobs:
        heard = parakeet_hears(model, cut(audio, *span_of(j)))
        low = [f"{t.text.strip()}({t.confidence:.2f})" for t in heard.tokens if t.confidence < 0.9]
        res[j["id"]]["free"]["pk3"] = heard.text.strip() + (f"   [low: {' '.join(low)}]" if low else "")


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
                                 "models, then the log-likelihood of each candidate wording under Whisper and "
                                 "Qwen. Higher wins; a gap under about 3 is a close call.")
    ap.add_argument("work")
    ap.add_argument("jobs", help='JSON list: {"id", "span": "mm:ss.s-mm:ss.s", "prompt": "...", "candidates": [...]}')
    ap.add_argument("--lang", default=None, help="language code, default the one of the passes")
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
    res, lang = {j["id"]: {"span": span_of(j), "free": {}, "scores": {}} for j in jobs}, a.lang or language_of(a.work)
    if not a.no_free:
        for name in {"co2", "ed2"} & {*for_language(lang)}:
            first_pass(name, audio, jobs, lang, res)
        parakeet_pass(MODELS["pk3"], audio, jobs, res)
    whisper_pass(MODELS["wv3"], audio, jobs, lang, res, not a.no_free)
    qwen_pass(MODELS["qw3"], audio, jobs, lang, res, not a.no_free)
    report(jobs, res)
    out = os.path.join(a.work, "scores_" + os.path.splitext(os.path.basename(a.jobs))[0] + ".json")
    json.dump(res, open(out, "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
