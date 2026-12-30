# Changelog

## 1.4.1, 2026-12-30

- `tlab uninstall` asks one question and leaves uv and ffmpeg alone.
- It also takes the tool's libraries out of uv's store. They stayed there until now, so their 1.3 GB was not really freed.

## 1.4.0, 2026-12-30

- **Take it off again when you are done.** `tlab uninstall` removes the speech models, the tool with its libraries and the item in Finder's menu. It asks first, and your transcripts stay. If you say so, uv and ffmpeg go too.
- The README said that `tlab demo` leaves nothing behind. That was wrong: uv keeps what it downloaded for it, 0.7 GB, until you run `uv cache clean`.

## 1.3.0, 2026-12-30

A job is now two commands: `tlab asr` and `tlab edit`.

- **A page to finish the text.** `tlab edit` opens it in your browser. It goes from one doubtful place to the next, plays it, shows what each model heard, and saves as you go. You name the speakers there and make the files. It comes from your own Mac and nobody else can reach it.
- **Speakers without marking.** `tlab asr` finds out who speaks by itself. `tlab speakers --speaker` is still there for two voices it confuses.
- **A worksheet.** `tlab asr` writes `worksheet.md`, the draft with a mark at every doubtful place, and `instructions.md`, so that an AI can go on from there.
- **A model that skipped a whole stretch has no say there.** Whisper now and then writes nothing for the opening of a call, and one mark then covered all of it.
- **More of the mistakes are marked.** A place where only Parakeet or only Qwen differs is now on the list too, and so is silence inside a sentence. In the six long recordings of the benchmark, 98% of the errors that another model had right get a mark. It was 77%.
- **Fewer marks that mean nothing.** British against American spelling, "Q four" against "Q4" and "Q and A" against "Q&A" are no longer listed.
- **Danish.** Whisper writes the draft of a Danish call, and Edda, a model trained on Danish speech, checks it. Danish numbers in words are read as digits. A call that was run in the wrong language starts over when you run it again with the right one.
- **Names from the company's material.** `tlab asr call.mp3 --material slides.pdf report.pdf`
- **A quick draft.** `--quick` runs only the first model and the speakers.
- `tlab asr` keeps the Mac awake while it works. Before, a long call stopped halfway when nobody touched the keyboard.
- **Subtitles.** `tlab srt` writes `.srt` and `.vtt`, also for a translation.
- **A page to read along.** `tlab page` puts the text and the sound in one web page.
- **Right-click in Finder.** `tlab finder` puts Transcribe in the menu.
- **A report on a platform's transcript.** `tlab compare --platform` says how many of its words are wrong at the least, and which.
- **Parakeet no longer skips.** On long recordings it left out half a minute of speech now and then. It now gets shorter pieces, which more than halved its errors there.
- `tlab demo` opens the demo call on the new page. The walk through the finished job is `tlab demo --terminal`.
- `tlab words` and `tlab acoustics` print times in minutes and seconds.
- The demo job was done a third time, from the worksheet, and so were 15 minutes of a real call: 38 errors were left in 1,721 words, of 77 in the draft. [The demo page](docs/demo.md) tells what that shows and what it does not.
- The benchmark has three new parts: six long recordings whose text was corrected by hand, Danish, and the speakers. It also shows what the first version of that page left out: no rule made of votes or scores does better than keeping the draft. The marks tell you where to listen, not what to write.
- To update: `uv tool upgrade transcript-lab`. The next run downloads the two small models for the speakers, 0.2 GB, and for Danish Edda, 3 GB. A work folder made with an earlier version still works.

## 1.2.0, 2026-12-30

- Two new models. Cohere Transcribe 2.0 takes the place of Parakeet v2, and Qwen3-ASR 1.7B that of Whisper large-v3 turbo. The passes are now called `co2`, `pk3`, `wv3` and `qw3`, and `co2` is the first. A work folder made with an earlier version still works: `tlab compare WORK --ref pk2` gives the list as it was.
- To update: `uv tool upgrade transcript-lab`. The next run downloads the two new models, about 5 GB.
- `bench/` measures the choice on 22 stretches of real earnings calls. [Choosing the models](docs/choosing-the-models.md) has the results.
- `--prompt` now helps all through the call: Qwen has the names at hand in every stretch, and `tlab compare` lists a place where one of them was written differently even if only one pass has it right.
- `tlab score` asks Whisper and Qwen, two models with different habits, instead of two versions of Whisper.
- `tlab verify` lists what the first two passes both heard and the final text leaves out.
- `tlab compare` and `tlab verify` read a number in words as the same number in digits, because Qwen and Parakeet now and then write a whole stretch that way. `tlab compare` also says how many of the places it shows.
- `tlab asr` needs far less memory: 6.0 GB at most on the demo call, against 16.9 GB with version 1.1. It takes about the same time.
- The two new models are fetched at one fixed version each, the one that was measured.
- The demo job was done again with the new passes, blind as before. What its operator found unclear is now in the manual, such as how to search a call for a sound that is missing.

## 1.1.0, 2026-12-30

- `tlab demo` walks through the finished demo job, without a clone and without models.
- `tlab asr` makes its own folder next to the recording and leaves `draft.txt`, the first pass as plain text.
- The install steps use uv, which gets the right Python by itself. The old steps failed on a Mac with only Apple's Python 3.9.

## 1.0.0, 2026-12-29

The first public version. The tool was in private use before that.

- The `tlab` command with `asr`, `text`, `speakers`, `compare`, `score`, `words`, `acoustics`, `verify` and `docx`.
- Four passes from two model families, run locally with MLX.
- Speaker labels from voice models trained on stretches you choose.
- A Word file from a final transcript, from the built-in template or your own.
- A synthetic demo call with its work folder, a flawed platform transcript, a fact sheet and an answer key.
- Docs, tests, figures, short films and a static page that shows the demo.

The commits of 29 December were put together afterwards from the log of that day's work, and each one holds its files as they were at that time. Left out are a trial version of the demo job, an earlier take of the walkthrough film and one line with a path in the job's log.
