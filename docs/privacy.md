# Privacy

## Your recording stays on your machine

The models run locally. The code in this repository has no account, no API key, no telemetry and no network calls of its own. It reads your files, runs ffmpeg and the model libraries, and writes files.

Give `tlab asr` a local file. The path is passed to ffmpeg as it is, and ffmpeg can also open addresses on a network.

## Model downloads

The models are downloaded from Hugging Face on first use and cached on your machine. That is done by the model libraries, not by this code. They contact the hub again on later runs, to check the cached files.

Cohere Transcribe and Qwen3-ASR are fetched at one fixed version each, the one that was measured. For Qwen that is a safeguard as well: the library that runs it would also run Python code from the model's folder. The fixed version holds none, and a later one is never fetched.

To keep the libraries from contacting the hub once the models are there:

```
export HF_HUB_OFFLINE=1
```

The hub library also has its own usage reporting in request headers. `HF_HUB_DISABLE_TELEMETRY=1` turns it off.

## What a work folder holds

- `audio16k.wav`: the whole recording.
- `pass_*.json`, `draft.txt`, `regions.json`, `scores_*.json`: the spoken content, in text.
- `speakers.json`: who said what, with the names you gave.
- `speaker_frames.npz`: how well each moment matches each speaker's voice, pitch and the names. It is derived from voices.

Treat the folder, `final.txt` and the Word file as you treat the recording. Delete them when you no longer need them. Keep them out of version control and shared folders unless the recording may go there too.

## Three places that are easy to miss

- An AI that writes the final text for you reads the transcripts. If it runs online, that text leaves your machine.
- `tlab score` writes each clip to a temporary file for Parakeet, in the system's temporary directory, and deletes it when the pass is done. If the run is broken off, the file may stay behind.
- `tlab docx --template FILE` copies everything in the template except the body, so its document properties, header, footer and any comments go into your new file. Check them before you send it. The built-in template has no author.
