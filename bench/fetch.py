import csv
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
TEXT = "https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings22/transcripts/force_aligned_nlp_references/{}.aligned.nlp"
SOUND = "https://media.githubusercontent.com/media/revdotcom/speech-datasets/main/earnings22/media/{}.mp3"


def download(url, path):
    subprocess.run(["curl", "-sfL", "--retry", "3", url, "-o", str(path)], check=True)


def fetch(call):
    name, start, end = call["call"], call["from"], call["to"]
    folder = WORK / name
    if (folder / "said.json").exists():
        return f"{name}: there already"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        text, sound = Path(tmp, "text"), Path(tmp, "sound.mp3")
        download(TEXT.format(name), text)
        download(SOUND.format(name), sound)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(start), "-t", str(round(end - start, 2)),
                        "-i", str(sound), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(folder / "audio16k.wav")], check=True)
        rows = list(csv.DictReader(text.open(encoding="utf8"), delimiter="|", quoting=csv.QUOTE_NONE))
    inside = [k for k, r in enumerate(rows) if r["ts"] and r["endTs"] and start <= float(r["ts"]) and float(r["endTs"]) <= end]
    words = []
    for r in rows[inside[0]:inside[-1] + 1]:
        timed = r["ts"] and r["endTs"]
        words.append({"w": r["token"] + r["punctuation"], "s": round(float(r["ts"]) - start, 3) if timed else None,
                      "e": round(float(r["endTs"]) - start, 3) if timed else None})
    (folder / "said.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf8")
    return f"{name}: {len(words)} words, {end - start:.0f} s, {call['country']}"


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(fetch, json.loads((HERE / "calls.json").read_text(encoding="utf8"))):
            print(line)
