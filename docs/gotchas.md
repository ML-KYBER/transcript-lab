# Gotchas

What the models and the recordings get wrong, and what to do about it. Most of these cost time on a real job before they were written down, and the demo call shows several of them.

## The models

- **Whisper with context loops.** With `condition_on_previous_text` on, Whisper repeats itself and invents names, such as the same thanks to a person who is not on the call, thirty times in a row. `tlab asr` runs it without context. `--prompt` then only helps the first 30 seconds.
- **Whisper copies ahead.** It sometimes writes a number or a phrase that is spoken later in the same 30-second window. For a disputed number, score a clip that ends before the repeat.
- **Whisper drops words.** Large-v3 skips words in quiet stretches. They show with `tlab compare --all`, as places where one pass stands alone.
- **Silence and music make words.** Where nobody speaks, Whisper writes "Thank you.", and in minutes of hold music Qwen can repeat one sound hundreds of times. Cohere Transcribe and Parakeet stay silent there. `--all` shows these places too, with `wv3` or `qw3` alone. Cut long music off the recording before you start.
- **Parakeet drops a stretch at a chunk seam.** The recording is transcribed in chunks of 120 seconds. Now and then a few words at a seam go missing. The other passes cover them.
- **Every pass spells a name the same wrong way.** Olborg for Aalborg, Sarah for Sara. `tlab compare` cannot show what all passes agree on. Give the names in `--prompt`: then at least Qwen writes them, and the place is in the list. Still search the passes for the names in the company's material.
- **Qwen writes the names you gave it.** That is what `--prompt` is for, and it is why its spelling of such a name proves nothing. Check that the other passes heard something that sounds like it.
- **Word times in `qw3` are borrowed.** Qwen writes no times, so each of its words has the time another pass gave it, and a word no other pass heard is placed between its neighbours. Good enough to find the place, not to cut a clip by.

## The recording

- **Noise gates cut syllables to digital silence.** In `tlab acoustics` the level reads 0. "Unchanged" and "changed" differ by one soft syllable, and a gate can take it. The audio cannot decide those: choose by the structure of the sentence and flag it.
- **Not every silence is a cut.** On a gated recording every pause reads 0 as well. Three signs together point to a lost syllable: the gap is longer than the other pauses inside a sentence, the next word starts at once at full level, and the sentence now contradicts what comes before it. On the demo call the gap is 0.74 seconds, and the other pauses inside a sentence by a speaker in the room last 0.30 seconds or less ([the log](../demo/job/log.md)).
- **Overlapping speech breaks the pitch track.** The margin between the voice models still shows who leads. Where it drops to about zero, the second voice comes in.
- **Webcast recordings are often dual mono.** Both stereo channels hold the same signal, so the channels do not separate the speakers.
- **Phone lines are narrow.** A caller's voice has no low end, and its pitch reads less reliably than a voice in the room, or as 0. The median pitch that `tlab speakers` prints then rests on a few words only.
- **Phone lines hiss.** In a caller's pauses the level stays above that of a voice in the room. On the demo call `tlab acoustics` reads about 20 there for the voices in the room and about 70 for the callers. Hiss just before and just after a one-word remark shows that a caller made it, also when the voice models cannot tell. It does not show which caller.

## Platform transcripts

A webcast platform's own transcript can read like a rewrite of a weak recognition pass. Faults to look for:

- speakers swapped, one speaker split into alternating turns, interjections missed.
- paragraphs broken in the middle of a sentence.
- invented sentences, wrong numbers, and now and then the opposite meaning.

Treat it as one more opinion, never as the starting text. `tlab compare --platform FILE --all` lists where it stands alone.
