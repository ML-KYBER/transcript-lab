import csv
import json
import subprocess
import tarfile
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
TEXT = "https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings22/transcripts/force_aligned_nlp_references/{}.aligned.nlp"
SOUND = "https://media.githubusercontent.com/media/revdotcom/speech-datasets/main/earnings22/media/{}.mp3"
CORRECTED = ("https://huggingface.co/datasets/ArtificialAnalysis/Earnings22-Cleaned-AA/resolve/"
             "5999936ee3d8d3cde160e3c65a8cc6ff5b7c5276/")
DANISH = "https://huggingface.co/datasets/google/fleurs/resolve/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/da_dk/"
CLIPS = 150


def download(url, path):
    subprocess.run(["curl", "-sfL", "--retry", "3", url, "-o", str(path)], check=True)


def to_wav(sound, folder, *cut):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *cut, "-i", str(sound), "-ac", "1", "-ar", "16000",
                    "-c:a", "pcm_s16le", str(folder / "audio16k.wav")], check=True)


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
        to_wav(sound, folder, "-ss", str(start), "-t", str(round(end - start, 2)))
        rows = list(csv.DictReader(text.open(encoding="utf8"), delimiter="|", quoting=csv.QUOTE_NONE))
    inside = [k for k, r in enumerate(rows) if r["ts"] and r["endTs"] and start <= float(r["ts"]) and float(r["endTs"]) <= end]
    words = []
    for r in rows[inside[0]:inside[-1] + 1]:
        timed = r["ts"] and r["endTs"]
        words.append({"w": r["token"] + r["punctuation"], "s": round(float(r["ts"]) - start, 3) if timed else None,
                      "e": round(float(r["endTs"]) - start, 3) if timed else None})
    (folder / "said.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf8")
    return f"{name}: {len(words)} words, {end - start:.0f} s, {call['country']}"


def fetch_corrected(line):
    row = json.loads(line)
    folder = WORK / "corrected" / row["id"]
    if (folder / "said.json").exists():
        return f"{row['id']}: there already"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        sound = Path(tmp, "sound.mp3")
        download(CORRECTED + row["url"], sound)
        to_wav(sound, folder)
    words = [{"w": w, "s": None, "e": None} for w in row["transcript"].split()]
    (folder / "said.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf8")
    return f"{row['id']}: {len(words)} words, {row['duration']:.0f} s, corrected by hand"


def fetch_danish():
    folder, sound, words = WORK / "danish", [], []
    if (folder / "said.json").exists():
        return "danish: there already"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        clip, listed = Path(tmp, "clip"), Path(tmp, "listed")
        download(DANISH + "test.tsv", listed)
        said = {row[1]: row[2] for row in csv.reader(listed.open(encoding="utf8"), delimiter="\t", quoting=csv.QUOTE_NONE)}
        with subprocess.Popen(["curl", "-sfL", DANISH + "audio/test.tar.gz"], stdout=subprocess.PIPE) as curl:
            clips = tarfile.open(fileobj=curl.stdout, mode="r|gz")
            for member in clips:
                name = member.name.split("/")[-1]
                if member.isfile() and name in said:
                    clip.write_bytes(clips.extractfile(member).read())
                    done = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(clip), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                          check=True, capture_output=True)
                    sound.append(done.stdout)
                    words += [{"w": w, "s": None, "e": None} for w in said[name].split()]
                if len(sound) == CLIPS:
                    break
            curl.kill()
    with wave.open(str(folder / "audio16k.wav"), "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", ""))
        out.writeframes(bytes(32000).join(sound))
    (folder / "said.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf8")
    return f"danish: {len(words)} words, {sum(map(len, sound)) / 32000 / 60:.0f} minutes, {len(sound)} clips read aloud"


if __name__ == "__main__":
    print(fetch_danish(), flush=True)
    with ThreadPoolExecutor(4) as pool, tempfile.TemporaryDirectory() as tmp:
        for line in pool.map(fetch, json.loads((HERE / "calls.json").read_text(encoding="utf8"))):
            print(line)
        listed = Path(tmp, "corrected")
        download(CORRECTED + "earnings22_cleaned_aa_v1.jsonl", listed)
        for line in pool.map(fetch_corrected, listed.read_text(encoding="utf8").splitlines()):
            print(line)
