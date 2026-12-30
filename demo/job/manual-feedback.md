# Feedback on the manual and the tool

What was unclear, wrong or missing while two calls were finished with nothing but the manual and the tool.

## Before the start

- `steps.md`, table of options, `--material`: "(.pdf, .pptx, .docx, .txt)". The help of `asr` says the same. An .md file works too, but nobody can know that before trying. Name it in both places.
- `asr` prints "30 names from the material" and does not show them. They can only be found inside `pass_qw3.json`. The list held "Name", "Role", "Key", "New", "Free" and "Net" from the table heads. Print the list, or write it into `instructions.md`, so a missing name is seen before the text is written.
- The last line of `asr` is "next: tlab edit work". For somebody who works from the files, the next step is `instructions.md`. Name both.

## The worksheet and the instructions

- The marks in `worksheet.md` have no time, apart from "another voice". `words`, `acoustics` and `score` all need one, so every mark has to be looked up first. This cost more time than anything else in the short call. Put the time into the mark, such as `[9 silence, 02:49.6: ...]`.
- `compare` lists the same places with times, but without the numbers of the worksheet. The two lists cannot be laid side by side.
- Mark 14, "silence: no sound at all for 0.8 s", stood between the last word of one speaker and the first word of the next. The mark right after it said that another voice starts there. A pause between two speakers is no lost syllable. Drop the silence mark where the voice changes.
- `instructions.md` and `house-style.md` do not agree about a place that cannot be decided. The instructions say "If you cannot decide, keep the draft and put the place on your list". The house style says "Choose by the structure of the sentence and by the company's material". For the cut word at 02:49 the first gives "changed" and the second "unchanged". The example under "silence" in the instructions points to the second. Say so in the rule.
- `instructions.md` is meant to be enough by itself ("ask it to follow `instructions.md`"), but these rules are only in `house-style.md`: "$50 million" against "USD 70 million", "Q3 '24", dates as spoken, capitals for business areas, hyphens after the company's material or most of the passes, and keeping a first word such as "And" when a restart is dropped. Copy them over, or link the page.

## The commands

- `steps.md`, "What was heard": `words` with `--speakers` shows "the voice, its lead and the pitch of every word". The pitch was 0 for every word, and `speakers` printed 0Hz for every turn. `acoustics` does show a pitch. If the pitch track only exists after `speakers --speaker`, say so.
- `srt --help`: "Writes NAME.srt and NAME.vtt next to the text they are made from". From `final.txt` it wrote `subtitles.srt` and `subtitles.vtt`.
- `docx` ends each line with a percentage (100%, 99%, 98%) and does not say of what.
- `score` prints nothing while it waits for the computer to be free. For more than four minutes there was no way to tell waiting from hanging. One line, "waiting, the computer is busy", would do.
- `steps.md`, "How well a wording fits", says what to make of two scores that both choose the draft and of two that both choose other words. It does not say what to do when they disagree. At 04:00 one put a wording first by 6 and the other put the opposite first by 27. One line would help, such as: they cancel out, go by the sound and the sentence.
- The same page asks for three clips where two people talk at once: "a clip that ends before the second voice, one that starts at it". When the second voice starts on top of the disputed word itself, both clips cut that word in half. Only the clip with the whole exchange was of use. Say that this one counts most then.
- `compare --platform` puts notation among the wrong numbers: "9" against "the ninth of", and "Q1 2027" against "Q127". It also lists "therefore 412" against "412" as a number, although the figure is the same. It is not clear whether these are in the 7.5%.

## Missing from the pages

- Dates. The house style wants them "as spoken", but two of four models write "9 February 2027" when "the ninth of February" is said. The passes alone cannot tell which it was. A line in `gotchas.md` that a date in digits proves nothing, and that `acoustics` shows the extra syllable of "of", would save time.
- The three signs of a lost syllable in `gotchas.md` were right and very useful. A fourth one settled the case here: the word comes back on the vowel, without its first consonant. In `acoustics` with `--step 0.005` the "ch" of "changed" is simply not there, while another "ch" shows as 0.08 seconds of noise without pitch.
