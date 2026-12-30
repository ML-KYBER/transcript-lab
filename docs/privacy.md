# Privacy

## Your recording stays on your machine

The models run locally. The code in this repository has no account, no API key, no telemetry and no network calls of its own. It reads your files, runs ffmpeg and the model libraries, and writes files.

Give `tlab asr` a local file. The path is passed to ffmpeg as it is, and ffmpeg can also open addresses on a network.

## The page in your browser

`tlab edit` is a web page that comes from your own Mac. The server behind it listens on 127.0.0.1 only, so no other computer can reach it. Its address holds a random key, and it takes requests only from its own page, so a website you have open in another tab can neither read the call nor change it. The page loads nothing from the internet and stops ten minutes after you close it.

A browser keeps addresses in its history. The address of a page that has stopped opens nothing.

## The page you make

`tlab page` puts the whole recording and the text in one file. Whoever has the file has the call. It loads nothing from the internet and sends nothing.

## Voices

To know who speaks through a whole call, the tool compares voices. For that it makes a set of numbers from each voice, which is used once and never saved. The names come from you: the tool does not recognise people, and it knows nobody from an earlier call. `speaker_frames.npz` holds, for every hundredth of a second, how strongly each voice of this call is heard.

## Model downloads

The models are downloaded from Hugging Face on first use and cached on your machine. That is done by the model libraries, not by this code. They contact the hub again on later runs, to check the cached files. `tlab uninstall` removes the models.

All models except Parakeet and Whisper are fetched at one fixed version each, the one that was measured. For Qwen that is a safeguard as well: the library that runs it would also run Python code from the model's folder. The fixed version holds none, and a later one is never fetched.

To keep the libraries from contacting the hub once the models are there:

```
export HF_HUB_OFFLINE=1
```

The hub library also has its own usage reporting in request headers. `HF_HUB_DISABLE_TELEMETRY=1` turns it off.

## What a work folder holds

- `audio16k.wav`: the whole recording.
- `pass_*.json`, `draft.txt`, `worksheet.md`, `final.txt`, `edit.json`, `regions.json`, `scores_*.json`, the subtitles: the spoken content, in text.
- `speakers.json`: who said what, with the names you gave.
- `speaker_frames.npz`: which voice is heard when. It is derived from voices.

Treat the folder and the files you make from it as you treat the recording. Delete them when you no longer need them. Keep them out of version control and shared folders unless the recording may go there too.

## Three places that are easy to miss

- An AI that writes the final text for you reads the transcripts. If it runs online, that text leaves your machine.
- The company's material you give with `--material` is read on your machine as well, but the names from it are stored in the pass files.
- `tlab docx --template FILE` copies everything in the template except the body, so its document properties, header, footer and any comments go into your new file. Check them before you send it. The built-in template has no author.
