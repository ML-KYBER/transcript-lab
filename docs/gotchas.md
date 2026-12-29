# Gotchas

What the models and the recordings get wrong, and what to do about it. Most of these cost time on a real job before they were written down, and the demo call shows several of them.

## The models

- **Whisper with context loops.** With `condition_on_previous_text` on, Whisper repeats itself and invents names, such as the same thanks to a person who is not on the call, thirty times in a row. `tlab asr` runs it without context. `--prompt` then only helps the first 30 seconds.
- **Whisper copies ahead.** It sometimes writes a number or a phrase that is spoken later in the same 30-second window. For a disputed number, score a clip that ends before the repeat.
- **Whisper drops and adds.** Large-v3 skips words in quiet stretches. Turbo adds a "thank you" after the last word of a recording. Both show up as words only one pass backs.
- **Parakeet v3 drops a stretch at a chunk seam.** The recording is transcribed in chunks of 120 seconds. Now and then a few words at a seam go missing. Parakeet v2 and Whisper cover them.
- **Every pass spells a name the same wrong way.** Lumovic for Lumavik, Sarah for Sara. `tlab compare` cannot show what all passes agree on. Search the passes for the names in the company's material.

## The recording

- **Noise gates cut syllables to digital silence.** In `tlab acoustics` the energy reads 0. The audio cannot decide those: choose by the structure of the sentence and flag it. "Unchanged" and "changed" differ by one soft syllable.
- **Overlapping speech breaks the pitch track.** The margin between the voice models still shows who leads.
- **Webcast recordings are often dual mono.** Both stereo channels hold the same signal, so the channels do not separate the speakers.
- **Phone lines are narrow.** A caller's voice has no low end, and its pitch reads less reliably than a voice in the room.

## Platform transcripts

A webcast platform's own transcript is often a language model's rewrite of a weak recognition pass. Typical faults:

- speakers swapped, one speaker split into alternating turns, interjections missed.
- paragraphs broken in the middle of a sentence.
- invented sentences, wrong numbers, and now and then the opposite meaning.

Treat it as one more opinion, never as the starting text.
