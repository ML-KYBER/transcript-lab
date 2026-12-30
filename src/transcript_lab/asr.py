import argparse
import glob
import json
import logging
import os
import re
import shlex
import shutil
import subprocess
import sys
import textwrap
import time

import numpy as np

from . import material, speakers, worksheet
from .models import EDDA, MODELS, cohere_reads, cut, for_language, load_audio_model, parakeet_hears, qwen_reads, words_of
from .passes import SR, ffmpeg, load, names, read_wav, require_mlx
from .timing import borrow_times, fill_times, sentences

TAKES_NAMES = ("wv3", "qw3")


def stay_awake():
    if shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])


def to_wav(src, work):
    wav, new = "audio16k.wav", "audio16k.new.wav"
    ffmpeg("-i", src, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", os.path.join(work, new))
    audio = read_wav(work, new)
    if os.path.exists(os.path.join(work, wav)) and glob.glob(os.path.join(glob.escape(work), "pass_*.json")):
        before = read_wav(work, wav)
        if len(audio) != len(before) or np.abs(audio - before).max(initial=0) > 0.01:
            os.remove(os.path.join(work, new))
            sys.exit(f"{work} holds the passes of another recording: give this one a folder of its own")
    os.replace(os.path.join(work, new), os.path.join(work, wav))
    return audio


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


def pieces(audio, seconds):
    from mlx_audio.stt.models.qwen3_asr.qwen3_asr import split_audio_into_chunks
    return split_audio_into_chunks(audio, SR, chunk_duration=seconds)


def run_parakeet(repo, audio):
    from parakeet_mlx import from_pretrained
    model, words = from_pretrained(repo), []
    for clip, at in pieces(audio, 30):
        words += whole_words((t.text, at + t.start, at + t.end, t.confidence) for t in parakeet_hears(model, clip).tokens)
    return words, sentences(words)


def whole_words(parts):
    out = []
    for text, start, end, p in parts:
        if out and not text.startswith(" ") and not out[-1]["w"].endswith(" "):
            out[-1].update(w=out[-1]["w"] + text, e=round(end, 3), p=min(out[-1]["p"], round(p, 4)))
        else:
            out.append({"w": text, "s": round(start, 3), "e": round(end, 3), "p": round(p, 4)})
    return [dict(w, w=w["w"].strip()) for w in out if w["w"].strip()]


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
        words += whole_words((w["word"], w["start"], w["end"], w.get("probability", 0)) for w in s.get("words", []))
    return words, sents


def apart(text):
    return re.sub(r"(\b[a-zæøåé]{2,}|(?<=\w)[.?!])(?=[A-ZÆØÅ][a-zæøåé]|[IÅØ]\b)", r"\1 ", text)


def run_edda(repo, audio, lang):
    from mlx_audio.stt.models.whisper.audio import N_FRAMES, log_mel_spectrogram, pad_or_trim
    from mlx_audio.stt.models.whisper.timing import find_alignment
    model, words = load_audio_model(repo), []
    tokenizer = model.get_tokenizer(language=lang)
    for clip, at in pieces(audio, 25):
        heard = model.generate(clip, language=lang, **EDDA).text
        text = apart(heard.strip())
        mel = pad_or_trim(log_mel_spectrogram(clip, n_mels=model.dims.n_mels), N_FRAMES, axis=-2).astype(model.dtype)
        parts = find_alignment(model, tokenizer, tokenizer.encode(" " + text), mel, min(N_FRAMES, len(clip) // 160)) if text else []
        words += whole_words((p.word, at + float(p.start), at + float(p.end), float(p.probability)) for p in parts)
    return words, sentences(words)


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


def stored(work, name):
    path = os.path.join(work, f"pass_{name}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf8") as f:
        return json.load(f)


def is_there(work, name, lang, prompt):
    d = stored(work, name)
    same = bool(d) and (d["model"], d["lang"]) == (MODELS[name], lang)
    return same and (name not in TAKES_NAMES or not prompt or d.get("prompt") == prompt)


def drop_other_languages(work, lang):
    for name in MODELS:
        d = stored(work, name)
        if d and d["lang"] != lang:
            os.remove(os.path.join(work, f"pass_{name}.json"))
            print(f"{name}: was in {d['lang']}, taken out")


def transcribe(name, audio, work, lang, prompt):
    repo, t0 = MODELS[name], time.time()
    if name == "co2":
        words, sents = run_cohere(repo, audio, lang)
    elif name == "ed2":
        words, sents = run_edda(repo, audio, lang)
    elif name == "pk3":
        words, sents = run_parakeet(repo, audio)
    elif name == "wv3":
        words, sents = run_whisper(repo, audio, lang, prompt)
    else:
        words, sents = run_qwen(repo, audio, lang, prompt, other_passes(work, name))
    out = {"name": name, "model": repo, "lang": lang, "prompt": prompt if name in TAKES_NAMES else None,
           "secs": round(time.time() - t0, 1), "words": words, "sents": sents}
    with open(os.path.join(work, f"pass_{name}.json"), "w", encoding="utf8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{name}: {len(words)} words in {out['secs']} s", flush=True)


def language_of(work):
    return next((d["lang"] for d in (stored(work, name) for name in MODELS) if d), "en")


def label_speakers(work, audio):
    first = names(work)[0]
    ws, path = speakers.draft_words(work, first), os.path.join(work, "speakers.json")
    if not ws:
        sys.exit("no speech was heard in this recording")
    if os.path.exists(path):
        with open(path, encoding="utf8") as f:
            there = json.load(f)
        if there["ref"] == first and [w["w"] for w in there["words"]] == [w["raw"] for w in ws]:
            print("speakers: there already")
            return
    t0 = time.time()
    spk, *found = speakers.find(ws, audio)
    speakers.write(work, first, ws, False, spk, *found)
    print(f"speakers: {len(spk)} voices in {time.time() - t0:.1f} s", flush=True)


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Transcribe a recording with four models, find out who speaks and write a "
                                 "draft and a worksheet with every doubtful place. Run it again and it only does what is not there yet.")
    ap.add_argument("audio", help="the recording, in any format ffmpeg reads")
    ap.add_argument("work", nargs="?", help="the work folder, made if missing; default NAME-transcript next to the recording")
    ap.add_argument("--quick", action="store_true", help="only the first model and the speakers: a draft in a fifth of the time")
    ap.add_argument("--lang", default=None, help="language code, default en; da is Danish")
    ap.add_argument("--material", nargs="+", default=[], metavar="FILE",
                    help="slides, a report or a list of names (.pdf, .pptx, .docx or plain text such as .txt and .md): the names in it are "
                    "given to the models")
    ap.add_argument("--prompt", default=None, help="names and terms, separated by commas. Qwen has them at hand all through the call, "
                    "Whisper in the first 30 seconds")
    ap.add_argument("--only", default="", help="comma-separated passes to run, for example wv3,qw3, also if they are there")
    a = ap.parse_args(argv)
    require_mlx()
    if a.only and not set(a.only.split(",")) <= set(MODELS):
        sys.exit(f"--only takes {', '.join(MODELS)}, not {a.only}")
    if not a.work:
        if not os.path.isfile(a.audio):
            sys.exit(f"there is no file {a.audio}")
        a.work = os.path.splitext(a.audio)[0] + "-transcript"
    given = material.names(a.material)
    prompt = ", ".join([*([a.prompt] if a.prompt else []), *given]) or None
    os.makedirs(a.work, exist_ok=True)
    stay_awake()
    audio = to_wav(a.audio, a.work)
    lang = a.lang or language_of(a.work)
    todo = a.only.split(",") if a.only else for_language(lang)[:1 if a.quick else None]
    print(f"audio: {len(audio) / SR / 60:.1f} min")
    if a.material:
        print(textwrap.fill(f"{len(given)} names from the material: {', '.join(given)}", 100, subsequent_indent="  "))
    if not a.only:
        drop_other_languages(a.work, lang)
    for name in todo:
        if not a.only and is_there(a.work, name, lang, prompt):
            print(f"{name}: there already")
        else:
            transcribe(name, audio, a.work, lang, prompt)
    label_speakers(a.work, audio)
    count, folder = worksheet.write(a.work), shlex.quote(a.work)
    print(f"\n{os.path.join(a.work, 'draft.txt')} has the text, not checked")
    print(f"{os.path.join(a.work, 'worksheet.md')} has the same text with {count} places to check")
    print(f"next: tlab edit {folder}, or let an AI follow {os.path.join(a.work, 'instructions.md')}")


if __name__ == "__main__":
    main()
