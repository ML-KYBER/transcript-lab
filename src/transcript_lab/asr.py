import argparse
import json
import logging
import os
import re
import shlex
import shutil
import subprocess
import sys
import time

import numpy as np

from .models import MODELS, cohere_reads, cut, for_language, load_audio_model, qwen_reads, words_of
from .passes import SR, align, load, names, norm, read_wav, require_mlx


def to_wav(src, work):
    dst = os.path.join(work, "audio16k.wav")
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg was not found. On a Mac: brew install ffmpeg")
    done = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-ac", "1", "-ar", str(SR),
                           "-c:a", "pcm_s16le", dst])
    if done.returncode:
        sys.exit(f"ffmpeg could not read {src}")
    return dst, read_wav(work)


def borrow_times(words, start, end, others):
    mine = [{"n": n, "k": k} for k, w in enumerate(words) for n in norm(w["w"])]
    for theirs in others:
        near, found = [t for t in theirs if start - 1 <= t["s"] <= end + 1], {}
        for tag, i1, i2, j1, _ in align(mine, near):
            for d in range(i2 - i1 if tag == "equal" else 0):
                found.setdefault(mine[i1 + d]["k"], []).append(near[j1 + d])
        for k, hits in found.items():
            if "s" not in words[k]:
                words[k].update(s=hits[0]["s"], e=hits[-1]["e"])


def fill_times(words, start, end):
    edges = np.cumsum([0] + [len(w["w"]) + 1 for w in words])
    spots = list(zip(edges, edges[1:] - 1, strict=False))
    known = {0: start, edges[-1] - 1: end}
    for w, (a, b) in zip(words, spots, strict=True):
        if "s" in w:
            known[a], known[b] = w["s"], w["e"]
    at = sorted(known)
    times = np.maximum.accumulate([known[x] for x in at])
    for w, spot in zip(words, spots, strict=True):
        w["s"], w["e"] = (round(float(np.interp(x, at, times)), 3) for x in spot)
    return words


def sentences(words):
    out, cur = [], []
    for k, w in enumerate(words, 1):
        cur.append(w)
        if k == len(words) or re.search(r"[.?!]\W*$", w["w"]):
            out.append({"s": cur[0]["s"], "e": cur[-1]["e"], "text": " ".join(c["w"] for c in cur)})
            cur = []
    return out


def run_cohere(repo, audio, lang):
    from mlx_audio.stt.models.cohere_asr_v2 import cohere_asr_v2
    cohere_asr_v2._MAX_ALIGNMENT_BYTES = 0
    logging.getLogger(cohere_asr_v2.__name__).setLevel(logging.ERROR)
    model, words = load_audio_model(repo), []
    for s in model.generate(audio, language=lang, word_timestamps=True).segments:
        said = words_of(s["text"], *cohere_reads(model, cut(audio, s["start"], s["end"]), lang, s["text"]))
        if len(said) == len(s["words"]):
            for w, t in zip(said, s["words"], strict=True):
                w.update(s=t["start"], e=t["end"])
        words += fill_times(said, s["start"], s["end"])
    return words, sentences(words)


def run_parakeet(repo, wav):
    from parakeet_mlx import from_pretrained
    r = from_pretrained(repo).transcribe(wav, chunk_duration=120, overlap_duration=15)
    words, sents = [], []
    for s in r.sentences:
        sents.append({"s": round(s.start, 3), "e": round(s.end, 3), "text": s.text.strip()})
        for t in s.tokens:
            if t.text.startswith(" ") or not words:
                words.append({"w": t.text.strip(), "s": round(t.start, 3), "e": round(t.end, 3), "p": round(t.confidence, 4)})
            else:
                words[-1]["w"] += t.text
                words[-1]["e"] = round(t.end, 3)
                words[-1]["p"] = min(words[-1]["p"], round(t.confidence, 4))
    return [w for w in words if w["w"]], sents


def run_whisper(repo, audio, lang, prompt, hst=2.0):
    import mlx_whisper
    from mlx_whisper.transcribe import ModelHolder
    r = mlx_whisper.transcribe(audio, path_or_hf_repo=repo, language=lang, word_timestamps=True,
                               condition_on_previous_text=False, initial_prompt=prompt,
                               hallucination_silence_threshold=hst)
    ModelHolder.model = None
    words, sents = [], []
    for s in r["segments"]:
        sents.append({"s": round(s["start"], 3), "e": round(s["end"], 3), "text": s["text"].strip()})
        merged = []
        for w in s.get("words", []):
            if merged and not w["word"].startswith(" ") and not merged[-1]["w"].endswith(" "):
                merged[-1]["w"] += w["word"]
                merged[-1]["e"] = round(w["end"], 3)
                merged[-1]["p"] = min(merged[-1]["p"], round(w.get("probability", 0), 4))
            else:
                merged.append({"w": w["word"], "s": round(w["start"], 3), "e": round(w["end"], 3),
                               "p": round(w.get("probability", 0), 4)})
        words += [dict(m, w=m["w"].strip()) for m in merged if m["w"].strip()]
    return words, sents


def run_qwen(repo, audio, lang, prompt, others):
    model, words = load_audio_model(repo), []
    for s in model.generate(audio, language=lang, system_prompt=prompt, chunk_duration=120, max_tokens=2400).segments:
        text = s["text"].strip()
        [read] = qwen_reads(model, cut(audio, s["start"], s["end"]), lang, prompt, [text])
        said = words_of(text, *read)
        borrow_times(said, s["start"], s["end"], others)
        words += fill_times(said, s["start"], s["end"])
    return words, sentences(words)


def other_passes(work, name):
    paths = [os.path.join(work, f"pass_{n}.json") for n in MODELS if n != name]
    return [load(p) for p in paths if os.path.exists(p)]


def write_draft(work):
    first, path = names(work)[0], os.path.join(work, "draft.txt")
    with open(os.path.join(work, f"pass_{first}.json"), encoding="utf8") as f:
        text = "\n".join(s["text"] for s in json.load(f)["sents"] if s["text"])
    with open(path, "w", encoding="utf8") as f:
        f.write("# Speaker\n" + text.replace("\n#", " #") + "\n")
    return first, path


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Transcribe a recording four times: Cohere Transcribe 2.0, "
                                 "Parakeet v3, Whisper large-v3 and Qwen3-ASR. Writes WORK/audio16k.wav, WORK/pass_*.json "
                                 "and WORK/draft.txt.")
    ap.add_argument("audio", help="the recording, in any format ffmpeg reads")
    ap.add_argument("work", nargs="?", help="the work folder, made if missing; default NAME-transcript next to the recording")
    ap.add_argument("--lang", default="en", help="language code, default en; Cohere Transcribe is left out for a language it does not know")
    ap.add_argument("--only", default="", help="comma-separated passes to run, for example wv3,qw3")
    ap.add_argument("--prompt", default=None, help="names and terms: Qwen uses them all through the call, Whisper in the first 30 seconds")
    a = ap.parse_args(argv)
    require_mlx()
    todo = a.only.split(",") if a.only else for_language(a.lang)
    if not set(todo) <= set(MODELS):
        sys.exit(f"--only takes {', '.join(MODELS)}, not {a.only}")
    if not a.work:
        if not os.path.isfile(a.audio):
            sys.exit(f"there is no file {a.audio}")
        a.work = os.path.splitext(a.audio)[0] + "-transcript"
    os.makedirs(a.work, exist_ok=True)
    wav, audio = to_wav(a.audio, a.work)
    print(f"audio: {len(audio) / SR / 60:.1f} min")
    for name in todo:
        repo, t0 = MODELS[name], time.time()
        if name == "co2":
            words, sents = run_cohere(repo, audio, a.lang)
        elif name == "pk3":
            words, sents = run_parakeet(repo, wav)
        elif name == "wv3":
            words, sents = run_whisper(repo, audio, a.lang, a.prompt)
        else:
            words, sents = run_qwen(repo, audio, a.lang, a.prompt, other_passes(a.work, name))
        out = {"name": name, "model": repo, "lang": a.lang, "prompt": a.prompt if name in ("wv3", "qw3") else None,
               "secs": round(time.time() - t0, 1), "words": words, "sents": sents}
        json.dump(out, open(os.path.join(a.work, f"pass_{name}.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print(f"{name}: {len(words)} words in {out['secs']} s")
    first, path = write_draft(a.work)
    print(f"\ndraft: {path}, the text of {first}, one sentence per line")
    print(f"next:  tlab compare {shlex.quote(a.work)}")


if __name__ == "__main__":
    main()
