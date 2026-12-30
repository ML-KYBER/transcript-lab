import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import time

from .passes import SR, names, read_wav, require_mlx

MODELS = {
    "pk2": ("parakeet", "mlx-community/parakeet-tdt-0.6b-v2"),
    "pk3": ("parakeet", "mlx-community/parakeet-tdt-0.6b-v3"),
    "wv3": ("whisper", "mlx-community/whisper-large-v3-mlx"),
    "wtu": ("whisper", "mlx-community/whisper-large-v3-turbo"),
}


def to_wav(src, work):
    dst = os.path.join(work, "audio16k.wav")
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg was not found. On a Mac: brew install ffmpeg")
    done = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-ac", "1", "-ar", str(SR),
                           "-c:a", "pcm_s16le", dst])
    if done.returncode:
        sys.exit(f"ffmpeg could not read {src}")
    return dst, read_wav(work)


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


def run_whisper(repo, audio, lang, prompt, hst):
    import mlx_whisper
    r = mlx_whisper.transcribe(audio, path_or_hf_repo=repo, language=lang, word_timestamps=True,
                               condition_on_previous_text=False, initial_prompt=prompt,
                               hallucination_silence_threshold=hst)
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


def write_draft(work):
    first, path = names(work)[0], os.path.join(work, "draft.txt")
    with open(os.path.join(work, f"pass_{first}.json"), encoding="utf8") as f:
        text = "\n".join(s["text"] for s in json.load(f)["sents"] if s["text"])
    with open(path, "w", encoding="utf8") as f:
        f.write("# Speaker\n" + text.replace("\n#", " #") + "\n")
    return first, path


def main(argv=None, prog=None):
    ap = argparse.ArgumentParser(prog=prog, description="Transcribe a recording four times: Parakeet v2 and v3, "
                                 "Whisper large-v3 and turbo. Writes WORK/audio16k.wav, WORK/pass_*.json and WORK/draft.txt.")
    ap.add_argument("audio", help="the recording, in any format ffmpeg reads")
    ap.add_argument("work", nargs="?", help="the work folder, made if missing; default NAME-transcript next to the recording")
    ap.add_argument("--lang", default="en", help="language code, default en; Parakeet v2 runs for English only")
    ap.add_argument("--only", default="", help="comma-separated passes to run, for example wv3,wtu")
    ap.add_argument("--prompt", default=None, help="names and terms for Whisper, used for the first 30 seconds")
    a = ap.parse_args(argv)
    require_mlx()
    if not a.work:
        if not os.path.isfile(a.audio):
            sys.exit(f"there is no file {a.audio}")
        a.work = os.path.splitext(a.audio)[0] + "-transcript"
    os.makedirs(a.work, exist_ok=True)
    wav, audio = to_wav(a.audio, a.work)
    print(f"audio: {len(audio) / SR / 60:.1f} min")
    todo = a.only.split(",") if a.only else [n for n in MODELS if a.lang == "en" or n != "pk2"]
    for name in todo:
        kind, repo = MODELS[name]
        t0 = time.time()
        if kind == "parakeet":
            words, sents = run_parakeet(repo, wav)
        else:
            words, sents = run_whisper(repo, audio, a.lang, a.prompt, 2.0 if name == "wv3" else None)
        out = {"name": name, "model": repo, "lang": a.lang, "secs": round(time.time() - t0, 1), "words": words, "sents": sents}
        json.dump(out, open(os.path.join(a.work, f"pass_{name}.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print(f"{name}: {len(words)} words in {out['secs']} s")
    first, path = write_draft(a.work)
    print(f"\ndraft: {path}, the text of {first}, one sentence per line")
    print(f"next:  tlab compare {shlex.quote(a.work)}")


if __name__ == "__main__":
    main()
