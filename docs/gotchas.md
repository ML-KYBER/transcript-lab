# Gotchas

What the models and the recordings get wrong, and what to do about it. Most of these cost time on a real job before they were written down, and the demo call shows several of them.

## The models

- **Whisper with context loops.** With `condition_on_previous_text` on, Whisper repeats itself and invents names, such as the same thanks to a person who is not on the call, thirty times in a row. `tlab asr` runs it without context. `--prompt` then only helps the first 30 seconds.
- **Whisper copies ahead.** It sometimes writes a number or a phrase that is spoken later in the same 30-second window. For a disputed number, score a clip that ends before the repeat.
- **Whisper drops words.** Large-v3 skips words in quiet stretches. That is why a place where only Whisper differs is left out of the list. `tlab compare --all` shows them.
- **Models put speech right.** A repeat, a slip or an odd little word is often corrected without a trace, and most of all by Whisper. In a clean transcript that is welcome. When every word counts, cut a clip of two to six words and give it to `tlab score`: with no sentence left to put right, the models write what was said.
- **A broken-off word becomes a real one.** The start of "supplemental" is written as "supply", and the whole word follows. A strange word right before a longer one that begins alike is usually a false start.
- **A clip has expectations of its own.** A few words by themselves can read like a title and lose an ending. A clip that stops in the middle of a sentence makes Whisper invent the rest. So take a short clip and a longer one, and where they disagree, go by the sound.
- **Silence and music make words.** Where nobody speaks, Whisper writes "Thank you.", and in minutes of hold music Qwen can repeat one sound hundreds of times. Cohere Transcribe and Parakeet stay silent there. Cut long music off the recording before you start.
- **Parakeet skips whole stretches when a piece is long.** Its library cuts a recording into pieces of two minutes. On long calls Parakeet then left out 10 to 50 seconds at a time, without a sign of it. `tlab asr` now cuts at quiet points into pieces of 30 seconds, which halved its errors. Remember it if you run Parakeet yourself.
- **Every pass spells a name the same wrong way.** Olborg for Aalborg, Sarah for Sara. No comparison can show what all passes agree on. Give the names with `--material` or `--prompt`: then at least Qwen writes them, and the place gets a mark. Still read the text once for the names in the company's material.
- **Qwen writes the names you gave it.** That is what they are for, and it is why its spelling of such a name proves nothing. Check that the other passes heard something that sounds like it.
- **A date in digits proves nothing.** Some models write "9 February" when the speaker says "the ninth of February". `tlab acoustics` shows the extra syllable of "of".
- **Word times in `qw3` are borrowed.** Qwen writes no times, so each of its words has the time another pass gave it, and a word no other pass heard is placed between its neighbours. Good enough to find the place, not to cut a clip by.

## The speakers

- **Two people under one name.** Voices that are alike, on the same kind of line, can be taken for one person. It shows when somebody answers a question of their own. [Mark them by hand](steps.md#speakers-by-hand).
- **One person under two names.** Somebody who speaks from the room first and over the phone later sounds like two people. In `tlab edit`, give both the same name.
- **The start and the end of a turn.** The last word of one speaker and the first of the next can be off by a word or two, above all where they talk at once.
- **A short remark has little voice in it.** "Yes." and "Right." can end up with the wrong speaker. Who is being answered says more than the voice.

## The recording

- **Noise gates cut syllables to digital silence.** In `tlab acoustics` the level reads 0. "Unchanged" and "changed" differ by one soft syllable, and a gate can take it. The audio cannot decide those: choose by the structure of the sentence and flag it.
- **Not every silence is a cut.** On a gated recording every pause reads 0 as well. Four signs together point to a lost syllable: the gap is longer than the other pauses inside a sentence, the next word starts at once at full level, it starts on its vowel with the first consonant missing, and the sentence now contradicts what comes before it. With `--step 0.005` the missing consonant shows best. On the demo call the gap is three quarters of a second, and the longest other pause in any turn of that speaker 0.3 seconds ([the log](../demo/job/log.md)).
- **Overlapping speech breaks the pitch track.** The margin between the voice models still shows who leads. Where it drops to about zero, the second voice comes in.
- **Webcast recordings are often dual mono.** Both stereo channels hold the same signal, so the channels do not separate the speakers.
- **Phone lines are narrow.** A caller's voice has no low end, and its pitch reads less reliably than a voice in the room, or as 0.
- **The pitch depends on the stretch you ask for.** On a phone line `tlab acoustics` can read 0 for a clear vowel in the middle of a long stretch. Ask for less than a second when the pitch matters.
- **Phone lines hiss.** In a caller's pauses the level stays above that of a voice in the room. On the demo call `tlab acoustics` reads about 20 there for the voices in the room and about 70 for the callers. Hiss just before and just after a one-word remark shows that a caller made it, also when the voice models cannot tell. It does not show which caller.

## Platform transcripts

A webcast platform's own transcript can read like a rewrite of a weak recognition pass. Faults to look for:

- speakers swapped, one speaker split into alternating turns, interjections missed.
- paragraphs broken in the middle of a sentence.
- invented sentences, wrong numbers, and now and then the opposite meaning.

Treat it as one more opinion, never as the starting text. `tlab compare WORK --platform FILE` checks it against the passes and says what is wrong with it.
