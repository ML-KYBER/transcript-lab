# Feedback on the manual

## steps.md

1. **Step 4, "With `--platform` the platform's wording is shown as an extra opinion".** It is shown only inside regions where the passes already disagree. The places where the platform alone differs are never listed, not even with `--all`. On this call that hid the most serious ones: "do see a risk", "under 20%", "1.42 billion", the margin of 14% and a whole invented sentence. The manual should say so and tell the reader to compare the platform text by eye, or the tool should list them.
2. **Step 5, "The higher log-likelihood wins".** Wrong when part of a word is missing from the recording. At 02:49 "changed" beat "unchanged" by 2 to 7 points in every clip, because the models score what is there and the missing part is not. The step needs a sentence such as: "Check the clip with `tlab acoustics` first. If there is a gap in it, the score does not count."
3. **Step 5** does not say where the scores are saved. A jobs file `NAME.json` gives `WORK/scores_NAME.json`.
4. **Step 5** says nothing about overlaps. The free transcription of a clip with two voices can be nonsense (one pass wrote "in the form of a film"). What helped was scoring the same place twice: once ending before the second voice, once starting at it.
5. **Step 3, "It prints ... every turn, and the short stretches where another voice takes over inside a turn".** A short turn that falls between two others is also swallowed. "Perfect. Thank you." by the caller was printed as the start of the moderator's turn, right before her own "Thank you, Tom." The list at the bottom does show it, but the manual describes that list as interjections only.
6. **Step 3** does not mention `--min`. My first run used the default and did not list the "Okay." at 03:36. The second run, with `--min 0.15` and more seeds, did. Recommend a low `--min` once the seeds are good.
7. **Step 3** could say that it is meant to be run twice: first with a few safe seeds, then again with longer ones chosen from the first result. That is what worked. The first run cut the end of a caller's question off and gave it to the CFO; the second did not.

## gotchas.md

8. **"Noise gates cut syllables to digital silence. In `tlab acoustics` the energy reads 0."** True, but on this recording energy 0 is also what every normal pause looks like: there are more than a hundred of them. What set the real gap apart was three things together: 0.74 seconds long in the middle of a clause, where other pauses inside a sentence by a speaker in the room last 0.3 seconds or less; the next word starting straight on its vowel, without its first consonant; and a sentence that then contradicts itself. Worth writing down, since no list in the tool points to it. All four passes agree on the wrong word, so `compare` is silent and `verify` complains only after you have fixed it.
9. **"Phone lines are narrow."** Add that a phone line also has a noise floor of its own. In `tlab acoustics` the callers' pauses read about 60 to 75, those of the speakers in the room about 10 to 30. The hiss just before and after a one-word interjection proves that a caller said it, when the voice margin is too small to decide (0.4 at 03:36).
10. Pitch on the phone line is worse than "less reliable": it reads 0 for most of the male caller's words, and one of his turns gets a median of 194 Hz against 129 Hz in another.

## house-style.md

11. **Slip or dropout?** "A slip that the speaker does not correct ... stays" and "When the audio cannot decide ... choose by the structure of the sentence" point in opposite directions for "the margin guidance is changed". The rule that connects them is missing: a slip stays only if the recording is intact at that point.
12. **Self-corrections.** "Keep the corrected word, drop the slip and the 'sorry'" does not cover a restart where the second try leaves out the first word: "And is that, sorry, is that at group margin?" I kept the "And".
13. **Currency** covers dollars only. I kept "million euros" as spoken. A line on euros would help.
14. **Dates and business areas** are not covered. I kept "the 9th of February 2027" as spoken, and took the capitals of Systems and Service from the fact sheet.
