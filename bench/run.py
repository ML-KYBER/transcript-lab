import argparse
import json
import time

from text import calls, corrected, danish, language, proper_names, strangers

from transcript_lab.asr import other_passes, run_cohere, run_edda, run_parakeet, run_qwen, run_whisper, whole_words
from transcript_lab.models import MODELS, for_language
from transcript_lab.passes import read_wav, require_mlx
from transcript_lab.timing import sentences

FOUR, DANISH = tuple(for_language("en")), tuple(for_language("da"))
CANDIDATES = {
    **{n: MODELS[n] for n in FOUR},
    "pk2": "mlx-community/parakeet-tdt-0.6b-v2",
    "pku": "selcukkubur/parakeet-ultra-mlx",
    "wtu": "mlx-community/whisper-large-v3-turbo",
}
NAMED, CROWDED = "qw3-named", "qw3-crowded"
LONG = "pk3-long"


def run_parakeet_long(repo, folder):
    from parakeet_mlx import from_pretrained
    heard = from_pretrained(repo).transcribe(str(folder / "audio16k.wav"), chunk_duration=120, overlap_duration=15)
    words = whole_words((t.text, t.start, t.end, t.confidence) for s in heard.sentences for t in s.tokens)
    return words, sentences(words)


def repo_of(name):
    return CANDIDATES.get(name) or MODELS[name[:3]]


def recordings(name):
    english = ([] if name in ("ed2", LONG) else calls()) + (corrected() if name in (*FOUR, LONG) else [])
    return english + (danish() if name in DANISH else [])


def transcribe(name, folder):
    repo, audio, lang = repo_of(name), read_wav(folder), language(folder)
    if name == "co2":
        return run_cohere(repo, audio, lang)
    if name == "ed2":
        return run_edda(repo, audio, lang)
    if name in ("qw3", NAMED, CROWDED):
        given = [] if name == "qw3" else sorted(proper_names(folder) + (strangers(folder) if name == CROWDED else []))
        return run_qwen(repo, audio, lang, ", ".join(given) or None, other_passes(folder, "qw3"))
    if name == LONG:
        return run_parakeet_long(repo, folder)
    if name.startswith("pk"):
        return run_parakeet(repo, audio)
    return run_whisper(repo, audio, lang, None, None if name == "wtu" else 2.0)


def main():
    everything = [*CANDIDATES, "ed2", NAMED, CROWDED, LONG]
    ap = argparse.ArgumentParser(description="Transcribe every call in bench/work with each candidate model, and the corrected "
                                 "recordings and the Danish clips with the four of the tool. Skips what is there.")
    ap.add_argument("passes", nargs="*", default=everything, help=f"default all: {' '.join(everything)}")
    passes = ap.parse_args().passes
    require_mlx()
    for name in passes:
        t0 = time.time()
        for folder in recordings(name):
            out = folder / f"pass_{name}.json"
            if not out.exists():
                t1 = time.time()
                words, sents = transcribe(name, folder)
                data = {"name": name, "model": repo_of(name), "lang": language(folder),
                        "secs": round(time.time() - t1, 1), "words": words, "sents": sents}
                out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8")
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
