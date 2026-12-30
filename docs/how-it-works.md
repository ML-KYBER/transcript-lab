# How it works

A recogniser gives you one text and no sign of where it is wrong. Transcript Lab asks four of them, lines up their answers and marks the places where they differ. It also works out who speaks. You or your AI write the final text, and the tool checks it and makes the files.

The commands, in the order of a job, are in [the steps](steps.md). The files they write are in [the data formats](data.md). This page explains what happens inside, with the names of the functions in `src/transcript_lab/`.

## Four models, four passes

`tlab asr` (`asr.py`) converts the recording to one channel at 16 kHz with ffmpeg (`to_wav`) and lets each model transcribe all of it. Each result is called a pass.

| Pass | Model | Runs through |
|---|---|---|
| `co2` | Cohere Transcribe 2.0, 14 languages | mlx-audio |
| `pk3` | Parakeet TDT 0.6b v3 | parakeet-mlx |
| `wv3` | Whisper large-v3 | mlx-whisper |
| `qw3` | Qwen3-ASR 1.7B | mlx-audio |
| `ed2` | Edda v0.2 large, in the place of `co2` for Danish | mlx-audio |

They come from different makers, are built differently and tend to fail in different ways. When they arrive at the same words, that is evidence for those words. When they differ, that is a place to listen. Agreement is not proof: all of them can spell a name the same wrong way (see [gotchas](gotchas.md)). What each model is and why it is in, with the measurements, is in [choosing the models](choosing-the-models.md).

**The first pass** is `co2`, or `wv3` in a language that Cohere Transcribe does not know. The draft, the speakers and the comparison are built on its words. `run_cohere` lets the model cut the recording at quiet points into stretches of 35 seconds at most. Cohere Transcribe is asked for every word, fillers included, and times each word itself. `cohere_reads` then has the model read its own text against the audio once more, which gives a probability for every token. A word's confidence is that of its weakest token.

**Parakeet** (`run_parakeet`) works in pieces of 30 seconds, cut at quiet points. In long chunks with an overlap, as its library suggests, it left out whole stretches of speech.

**Whisper** (`run_whisper`) gets three settings:

- `word_timestamps=True`, because the later steps work on word times.
- `condition_on_previous_text=False`. Each window is transcribed without the text of the one before, which stops Whisper from looping on its own words. The price is that names only reach the first window.
- `hallucination_silence_threshold=2.0`. It tells mlx-whisper to skip silences longer than 2 seconds when it suspects that text was invented over them.

**Qwen** (`run_qwen`) works in stretches of about two minutes, cut at quiet points, and gets the names you gave with every one of them. With shorter stretches it made more errors and wrote words into silence and music. It writes text without word times. `borrow_times` gives each word the time of the same word in the first other pass that heard it there, and `fill_times` puts the few that are left between their neighbours. That is why Qwen runs last.

**Edda** (`run_edda`) works in pieces of 25 seconds. It writes in the style of the text it was given last, so it gets three short sentences with capitals and full stops first (`OPENING`). It writes text without word times, and `find_alignment` from mlx-audio finds them in the model's attention.

The models are loaded one after the other, never two at once, and MLX may keep at most half a gigabyte of memory it no longer uses (`require_mlx`). The Mac does not fall asleep in the meantime (`stay_awake`). With `--quick` only the first pass runs. On a later run `is_there` skips every pass that was made with the same model, language and names.

## Names from the company's material

`material.names` reads slides, reports and lists. It collects the words that are written with a capital letter and never with a small one, joins those that stand together, and keeps the 120 most frequent. They go where the names in `--prompt` go: to Whisper and Qwen, which can be told what to expect. The other models take no names.

## One normaliser

Every comparison goes through `passes.norm`. It lowers the case, drops most punctuation and the fillers in `FILLERS`, removes thousands separators, writes `%` as `percent`, drops `$`, splits hyphenated words and maps a few spellings in `CANON` onto one. So two passes do not differ over a comma, an "um" or "all right" against "alright". The text in the pass files is left as the model wrote it.

Models also differ in how they write numbers, and some change from digits to words within one call. `passes.in_digits` reads "four hundred and twelve" as 412, "the twenty-first" as the 21st and the Danish "femoghalvtreds" as 55. `passes.spoken` goes on from there and is what decides whether two passes disagree. "Q four" is the same as "Q4", "Q and A" as "Q&A", and "utilisation" as "utilization".

## Who speaks

`tlab asr` works this out by itself, and `tlab speakers` does it again or learns the voices from stretches you give.

**Voices in a piece.** `voices.hear_pieces` cuts the recording into equal pieces of four minutes at most. A diarisation model, Nemotron 3 Diarization, hears each piece as a whole. For every hundredth of a second it gives up to eight voices a probability that they are speaking.

**One person through the whole call.** The model numbers the voices from the start in every piece. So `voice_prints` makes a print of each voice in each piece, with a small network that was trained to tell people apart (ECAPA). `same_people` joins the two that are most alike, again and again, until no two are more alike than 0.5 (`ALIKE`, a cosine). Two voices of the same piece are never joined, because the diarisation model heard them as two. The prints are not saved.

**Words.** Each voice now has a score in every frame: the log-odds that it is speaking. `label_words` averages them over a word, at most its first 0.45 seconds. The best voice gives the label. The margin is its lead over the second. A word with fewer than three frames of speech gets no label of its own.

**Smoothing.** A margin of 4 or more makes a word strong (`STRONG`). `smooth` relabels runs of weak words. Between two strong words of one speaker, they go to that speaker. Between two speakers, the run is split at its longest pause.

**Blips and sentences.** `absorb_blips` looks for a turn of one or two words inside another speaker's turn. It is absorbed unless each of its words has a margin of 8 or more (`CERTAIN`). A short, clear "Right." survives. `end_at_sentences` moves the start of a turn by a word or two when that puts it at the end of a sentence.

**Another voice inside a turn.** A label for each word misses a voice that speaks over another, or says something no pass wrote down. `other_voices` reports each stretch of 0.25 seconds or more inside a turn where another voice is heard. They get a mark in the worksheet and change nothing by themselves.

**By hand.** With `--speaker` the voices are learnt from the stretches you give (`learn`). `features` turns the audio into 38 numbers for every hundredth of a second, mel-frequency cepstral coefficients and their deltas. `voice_scores` fits a Gaussian mixture on each speaker's stretches and scores every frame under each of them. Pitch is a second witness, only where every speaker's median is at least 1.25 times the next lower one, and it never changes a label: when it points to the same speaker, the margin is raised to 4. From there on the steps are the same.

The constants are chosen values. Nothing in the code fits them to your recording.

## Finding the doubtful places

`places.find_places` compares every other pass with the first.

1. `passes.align` aligns them word by word, with `difflib.SequenceMatcher`.
2. `disputed` marks each position where some pass is not equal to the first, an insertion included. Marked positions that touch become one place.
3. `bound` maps the start and end of a place back to each pass, so you see what that pass heard there. `whole_words` widens it until every pass has whole words.

Now and then a pass leaves out a whole stretch, such as Whisper at the opening of a call. Where one pass has a gap of twelve words or more that the others do not have (`holes`), it is left out of the comparison there, and the worksheet says so. A stretch that two passes left out stays a place to check: the first pass may have made it up.

A place where the passes only write the same words in another way is dropped, such as "fourth quarter 2026" and "fourth quarter twenty twenty-six" (`passes.spoken`). The others are listed when one of these is true (`in_doubt`):

- two or more passes differ from the first.
- Parakeet or Qwen differs alone, in a call where Cohere Transcribe wrote the draft. [On real calls](choosing-the-models.md#the-list) they were right often enough. Whisper alone was not.
- a pass wrote a name you gave, and the first pass has something else.

In Danish, Edda decides instead of the first two: a place is listed when it heard something else than Whisper. Parakeet and Qwen make too many mistakes there to raise the alarm, but what they heard is shown in the mark.

`kind_of` says what is at stake: a number, a "not", a name, a small word such as "the", or another word. That is the order in which `tlab edit` shows them.

Two kinds of marks do not come from a comparison:

- **Silence** (`worksheet.silences`): at least a third of a second of digital silence inside a sentence. A noise gate or a dropout leaves that, and a syllable may be gone with it. All passes then hear the same wrong word. A silence where another voice starts or ends is only a pause between two people, and gets no mark.
- **Another voice**, from the speakers above.

`worksheet.py` puts all of this in `worksheet.md`, the draft with a mark at every place. `tlab compare` prints the same places as a list, and with `--all` the ones that were left out.

## The page

`tlab edit` (`edit.py`) starts a small web server on your Mac and opens its page. The page is one file of JavaScript without libraries, and it loads nothing from the internet.

The server listens on 127.0.0.1 only, so no other computer can reach it. Its address holds a random key, and it answers only requests that carry the key and its own host name. It takes changes only from its own page. A website in another tab can therefore neither read the call nor change it. Ten minutes after the last page is closed, it stops.

Every change is saved at once: the text in `final.txt`, and what you have settled in `edit.json`. If `final.txt` was changed by someone else in the meantime, that version is kept as `final-before.txt`, and the marks are found again in the new text (`moved`).

## Taking it off again

`tlab uninstall` (`uninstall.py`) asks the library that downloaded the models which of them are in its store, and removes only the ones named in `models.py`. The item in Finder's menu goes if it is ours. A program cannot well delete itself while it runs, so `tlab` ends by turning into a short shell script. There uv removes the tool, and then its libraries from uv's own store, by name. Programs that use the same libraries keep working, because each has its own copy. uv locks that store while a program runs through `uvx`. In that case the libraries stay after ten seconds of waiting, and it says how to remove them later.

## Looking closer

`tlab words` prints each pass in a time window. `tlab acoustics` (`acoustics.py`) prints level, pitch and the leading voice every 20 ms. A level of 0 is digital silence: there is nothing there to recognise.

`tlab score` (`score.py`) takes a list of clips, each with candidate wordings. First every model transcribes the clip on its own. A short clip is a new question: the model is not carried along by the minutes before it. Then Whisper and Qwen are asked how likely each candidate is (`whisper_pass`, `qwen_pass`). The decoder is given the sentence before the clip, then the candidate, then the end-of-text token, and the log-probabilities of all tokens are added up. That sum is the log-likelihood. It is negative, and closer to zero is better.

This is a different question from transcription. The model is not asked what it hears but which of your wordings fits the audio best. Read the result with care:

- The sum covers every token. Keep candidates identical apart from the words in doubt.
- The two models count in their own tokens. Compare the candidates within one model, never the numbers of one model with those of the other.
- A gap under about 3 is a close call.
- A clip longer than 30 seconds, the length of Whisper's input window, is refused.
- A model can prefer the wrong wording, above all where the recording holds no sound.

## Checking the text

`tlab verify` (`verify.py`) normalises your text, aligns it with every pass and prints three lists:

- **Heard by no pass.** Either you corrected a name or a notation on purpose, or there is something in the text that was never said.
- **Heard by two passes and left out.** Words that the first two passes (or the two you name with `--pair`) both have at the same place, and you do not. This includes words you replaced. Each should be a restart, a self-correction or a deliberate fix.
- **Backed by one pass only.** Your choice against the others, or a word only one pass caught.

It checks words, not speakers, punctuation or paragraphs.

## Making the files

All three files need a time for every word of the final text. `timing.time_words` takes it from the same word in the passes, first from `co2` and `pk3`, whose times are the most exact, then from the others. Words no pass heard are put between their neighbours.

**Word** (`docx.py`). The file is a template with the body replaced: the heading paragraph, then for each turn a bold label with name and time span, then the paragraphs. All other parts of the template are copied as they are. A turn where 80% of the words or fewer were matched is marked for you to check its time.

**Subtitles** (`srt.py`). `split` tries every way to cut a turn into subtitles and takes the cheapest. It costs something to break inside a phrase, to go over 20 characters a second, or to leave a subtitle very short. No subtitle holds more than 84 characters or 7 seconds of speech, and `lines` breaks it in two where that reads best. `times` lets a subtitle begin just before its first word, stay a moment after its last, and leaves a small gap before the next.

**The page to read along** (`page.py`). One web page with the text, the times and the sound as compressed audio inside. It needs no internet and no server.

## Checking a platform's transcript

`tlab compare --platform` (`platform_check.py`) sets a platform's transcript against the passes. A word counts as wrong only where no pass agrees with the platform and at least two agree with each other, or where a name you gave was heard. Places where the passes are divided are not counted, so the number is a minimum. Neither is another way of writing the same thing, such as "9 February" for "the ninth of February" or "Q1 2027" for "Q1 27" (`bare`). With the speakers it also shows which names of the platform cover more than one voice, and which remarks are missing.
