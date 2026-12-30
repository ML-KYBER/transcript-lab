import argparse
import json
import time

from text import calls, proper_names

from transcript_lab.asr import other_passes, run_cohere, run_parakeet, run_qwen, run_whisper
from transcript_lab.models import MODELS
from transcript_lab.passes import read_wav, require_mlx

CANDIDATES = {
    **MODELS,
    "pk2": "mlx-community/parakeet-tdt-0.6b-v2",
    "pku": "selcukkubur/parakeet-ultra-mlx",
    "wtu": "mlx-community/whisper-large-v3-turbo",
}
NAMED = "qw3-named"


def transcribe(name, folder):
    repo, audio = CANDIDATES.get(name, MODELS["qw3"]), read_wav(folder)
    if name == "co2":
        return run_cohere(repo, audio, "en")
    if name in ("qw3", NAMED):
        given = ", ".join(proper_names(folder)) if name == NAMED else None
        return run_qwen(repo, audio, "en", given, other_passes(folder, "qw3"))
    if name.startswith("pk"):
        return run_parakeet(repo, str(folder / "audio16k.wav"))
    return run_whisper(repo, audio, "en", None, None if name == "wtu" else 2.0)


def main():
    ap = argparse.ArgumentParser(description="Transcribe every call in bench/work with each candidate model. Skips what is there.")
    ap.add_argument("passes", nargs="*", default=[*CANDIDATES, NAMED], help=f"default all: {' '.join(CANDIDATES)} {NAMED}")
    passes = ap.parse_args().passes
    require_mlx()
    for name in passes:
        t0 = time.time()
        for folder in calls():
            out = folder / f"pass_{name}.json"
            if not out.exists():
                t1 = time.time()
                words, sents = transcribe(name, folder)
                data = {"name": name, "model": CANDIDATES.get(name, MODELS["qw3"]), "lang": "en",
                        "secs": round(time.time() - t1, 1), "words": words, "sents": sents}
                out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8")
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
