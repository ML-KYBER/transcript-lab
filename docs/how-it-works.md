# How it works

A recogniser gives you one text and no sign of where it is wrong. Transcript Lab asks four recognisers, lines up their answers and sends you to the places where they differ. There it gives you more evidence from the audio. You or your AI write the final text and you decide.

The commands, in the order of a job, are in [the steps](steps.md). The files they write are in [the data formats](data.md). This page explains what happens inside, with the names of the functions in `src/transcript_lab/`.

## Four passes, four models

`tlab asr` (`asr.py`) converts the recording to one channel at 16 kHz with ffmpeg (`to_wav`) and transcribes it four times.

| Pass | Model | Runs through |
|---|---|---|
| `co2` | Cohere Transcribe 2.0, 14 languages | mlx-audio |
| `pk3` | Parakeet TDT 0.6b v3 | parakeet-mlx |
| `wv3` | Whisper large-v3 | mlx-whisper |
| `qw3` | Qwen3-ASR 1.7B | mlx-audio |

The four come from four makers, are built differently and tend to fail in different ways. When they arrive at the same words, that is evidence for those words. When they differ, that is a place to listen. Agreement is not proof: all four can spell a name the same wrong way (see [gotchas](gotchas.md)). Why these four, with the measurements, is in [choosing the models](choosing-the-models.md).

`run_cohere` lets the model cut the recording at quiet points into stretches of 35 seconds at most. Cohere Transcribe is asked for every word, fillers included, and times each word itself, one stretch after the other, so that a long call needs no more memory than a short one. The word times make it the first pass: the speaker labels and the draft are built on its words. `cohere_reads` then has the model read its own text against the audio once more, which gives a probability for every token. A word's confidence is that of its weakest token.

`run_parakeet` transcribes in chunks of 120 seconds with 15 seconds of overlap, so a long recording is handled piece by piece and a word cut at the end of one chunk is heard again in the next. Parakeet answers in tokens. The function joins tokens into words, and here too a word's confidence is that of its weakest token.

`run_whisper` sets three things:

- `word_timestamps=True`, because the later steps work on word times.
- `condition_on_previous_text=False`. Each window is transcribed without the text of the one before, which stops Whisper from looping on its own words. The price is that `--prompt` only reaches the first window.
- `hallucination_silence_threshold=2.0`. It tells mlx-whisper to skip silences longer than 2 seconds when it suspects that text was invented over them.

`run_qwen` works in stretches of about two minutes, cut at quiet points, and gives the names in `--prompt` to every one of them. With shorter stretches it made more errors and wrote words into silence and music. Qwen3-ASR writes text without word times. `borrow_times` gives each word the time of the same word in the first other pass that heard it there, and `fill_times` puts the few that are left between their neighbours. That is why Qwen runs last: in a folder without other passes its times are only rough. `qwen_reads` gives the confidence, as for Cohere.

The models are loaded one after the other, never two at once, and MLX may keep at most half a gigabyte of memory it no longer uses (`require_mlx`).

At the end `write_draft` puts the sentences of the first pass in `draft.txt`, one per line.

## One normaliser

Every comparison goes through `passes.norm`. It lowers the case, drops most punctuation and the fillers in `FILLERS`, removes thousands separators, writes `%` as `percent`, drops `$`, splits hyphenated words and maps a few spellings in `CANON` onto one. So two passes do not differ over a comma, an "um" or "all right" against "alright". The text in the pass files is left as the model wrote it.

Models also differ in how they write numbers, and Qwen and Parakeet can change from digits to words within one call. `passes.in_digits` reads "four hundred and twelve" as 412 and "the twenty-first" as the 21st. `compare` and `verify` ask it before they list a place, so a number in words is no disagreement.

## Finding the disputes

`tlab compare` (`compare.py`) takes one pass as the reference, the first in the order `co2`, `pk3`, `wv3`, `qw3` unless you give `--ref`.

1. `passes.align` aligns every other pass to the reference, word by word, with `difflib.SequenceMatcher`.
2. `disputed` marks each reference position where some pass is not equal to it, an insertion included. Marked positions that touch become one region.
3. `bound` maps the start and end of a region back to each pass, so you see what that pass heard there.

`differing` puts these together. `differ` lists the passes whose words are not the reference's, and a region where none is left, because they only write a number in another way, is dropped. Regions where fewer than two passes differ are not printed without `--all`, because a single dissenter is usually wrong. They are still in `regions.json`. If the reference is the one that is wrong, the other three differ from it and the region is printed. One kind of single dissenter is printed all the same: a pass that wrote a word from your `--prompt` where the reference has something else. Often that is a name the other passes misspell.

A platform transcript given with `--platform` is read by `passes.platform_words` and shown as `pl`. It adds an opinion and never creates a region or counts in `differ`, unless you ask for `--all`: then the places where only the platform differs are listed too.

## Settling a dispute

`tlab score` (`score.py`) takes a list of clips, each with candidate wordings.

First, all four models transcribe the clip on its own. A short clip is a new question: the model is not carried along by the minutes before it. Whisper runs at temperature 0, and Whisper and Qwen get your prompt. Cohere and Parakeet take none. Parakeet's tokens with a confidence under 0.9 are listed after its text.

Then Whisper and Qwen are asked how likely each candidate is (`whisper_pass`, `qwen_pass`). Each encodes the clip once. For each candidate the decoder is given the prompt (for Whisper as previous text, its last 200 tokens, for Qwen as context), then the candidate, then the end-of-text token, and the log-probabilities of all tokens of the candidate and the end are added up. That sum is the log-likelihood. It is negative, and closer to zero is better.

This is a different question from transcription. The model is not asked what it hears but which of your wordings fits the audio best, with the previous sentence as context.

Read the result with care:

- The sum covers every token. Keep candidates identical apart from the words in doubt.
- The two models count in their own tokens. Compare the candidates within one model, never the numbers of one model with those of the other.
- A gap under about 3 is a close call. This is a rule of thumb from [the benchmark](choosing-the-models.md), stated in the command's help. The command does not act on it.
- A clip longer than 30 seconds, the length of Whisper's input window, is refused.
- A model can prefer the wrong wording, above all where the recording holds no sound.

## Who speaks

`tlab speakers` (`speakers.py`) does not work out how many people there are. You name them and give each one or more stretches that are certainly theirs, the seed stretches.

**Features.** `features` cuts the audio into frames 10 ms apart. For each it takes 20 mel-frequency cepstral coefficients (MFCC) over a 25 ms window and their deltas, and drops the first of each, which follows loudness more than voice. That leaves 38 numbers per frame. The frames louder than the 35th percentile count as voiced. This is an energy rule, not a voicing detector.

**Voice models.** `voice_scores` fits one Gaussian mixture per speaker on the voiced frames of that speaker's seed stretches: one component per 400 frames (4 seconds), at least 2 and at most 32, with diagonal covariances and a fixed random seed. Every frame of the recording is then scored under every model.

**Words.** `label_words` averages each model's score over the voiced frames of a word, at most its first 0.45 seconds. The best model gives the label. The margin is the lead of the best over the second, in log-likelihood per frame. A word with fewer than 3 voiced frames gets no label of its own.

**Pitch.** `pitch_track` estimates pitch between 60 and 350 Hz. `pitch_separates` allows it as evidence only if every speaker has a median and each median is at least 1.25 times the next lower one. Closer voices would turn pitch into noise. Even then pitch never changes a label. When the word's pitch points to the same speaker as the voice model, and is closer to that speaker's median than to any other by a clear step, the margin is raised to at least 4.

**Smoothing.** A margin of 4 or more makes a word strong (`STRONG`). `smooth` relabels runs of weak words. Between two strong words of one speaker, they go to that speaker. Between two speakers, the run is split at its longest pause.

**Blips.** `absorb_blips` looks for a turn of one or two words inside another speaker's turn. It is absorbed unless each of its words has a margin of 8 or more (`CERTAIN`). A short, clear "Right." survives. A doubtful one does not.

**Interjections.** A word-level label misses a voice that speaks over another or says something no pass wrote down. `print_interjections` smooths the voice scores over 0.3 seconds and reports each stretch inside a turn where another voice leads by more than 4, more than half the frames are voiced and the stretch lasts at least `--min` seconds (0.25 by default). The first and last 0.2 seconds of a turn are skipped. These are printed for you to check and change nothing.

The constants 4, 8 and 1.25 are chosen values. Nothing in the code fits them to your recording.

## Looking closer

`tlab words` prints each pass in a time window. `tlab acoustics` (`acoustics.py`) prints level, pitch and the leading voice every 20 ms. A level of 0 is digital silence, for instance after a noise gate: there is nothing there to recognise.

## Writing and checking

You write `final.txt`. No command writes it for you.

`tlab verify` (`verify.py`) normalises your text, aligns it with every pass and prints three lists:

- **Heard by no pass.** Either you corrected a name or a notation on purpose, or you typed something that was never said.
- **Heard by two passes and left out.** Words that the first two passes (or the two you name with `--pair`) both have at the same place, and you do not. This includes words you replaced. Each should be a filler, a restart, a self-correction or a deliberate fix.
- **Backed by one pass only.** Your choice against three others, or a word only one pass caught.

It checks words, not speakers, punctuation or paragraphs.

## The Word file

`tlab docx` (`docx.py`) reads the turns with `passes.read_final`, aligns all your words to every pass and takes each word's time from the first pass that has it. A turn starts with its first matched word and ends with its last. A turn where 80% of the words or fewer matched is marked for you to check the time. A turn that no pass wrote down, such as an interjection they all missed, borrows the time of the turn beside it and is marked too. If no turn matches at all, the build stops.

The file is a template with the body replaced: the heading paragraph, then for each turn a bold label with name and time span, then the paragraphs. All other parts of the template are copied as they are.
