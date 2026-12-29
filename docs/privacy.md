# Privacy

## Your recording stays on your machine

The models run locally. The code in this repository has no account, no API key, no telemetry and no network calls of its own. It reads your files, runs ffmpeg and the model libraries, and writes files.

Give `tlab asr` a local file. The path is passed to ffmpeg as it is, and ffmpeg can also open addresses on a network.

## Model downloads

The models are downloaded from Hugging Face on first use and cached on your machine. That is done by the model libraries, not by this code. They contact the hub again on later runs, to check the cached files. To stop that once the models are there:

```
export HF_HUB_OFFLINE=1
```

The hub library also has its own usage reporting in request headers. `HF_HUB_DISABLE_TELEMETRY=1` turns it off.

## What a work folder holds

- `audio16k.wav`: the whole recording.
- `pass_*.json`, `regions.json`, `scores_*.json`: the spoken content, in text.
- `speakers.json`: who said what, with the names you gave.
- `speaker_frames.npz`: how well each moment matches each speaker's voice, pitch and the names. It is derived from voices.

Treat the folder, `final.txt` and the Word file as you treat the recording. Delete them when you no longer need them. Keep them out of version control and shared folders unless the recording may go there too.

## Two places that are easy to miss

- `tlab score` writes each clip to a temporary file for the Parakeet models, in a new folder under the system's temporary directory, and does not delete it. The last clip stays there until the system or you clear it. `--no-free` skips this step.
- `tlab docx --template FILE` copies everything in the template except the body, so its document properties, header, footer and any comments go into your new file. Check them before you send it. The built-in template has no author.
