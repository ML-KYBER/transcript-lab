# From the worksheet to the final text

This folder holds a recording that was transcribed by several speech models. `worksheet.md` is the draft, with a mark at every place that needs a decision. Your job is to write `final.txt` from it: what was said, word for word, without the noise of speaking. An hour of talk is about 9,000 words, so work through it in parts and leave nothing out.

## The marks

```
[12 number, 31:07.4: 30 | 13 (pk3, wv3) | nothing (qw3)]
```

The number of the place comes first, then its kind and its time in the recording. The words of the draft come next, then what the other models heard, with their names. Write the words that were said in the place of the whole mark.

- **number, not, name:** a mistake here changes the meaning. Compare with the company's slides or report if you have them.
- **silence:** the recording holds nothing at all for a moment inside a sentence. Part of a word can be gone, and then every model hears the same wrong word. "It was possible to get in", right after "the door was locked", was "impossible". If the sentence makes sense as it stands, it was only a pause.
- **another voice:** somebody else is heard inside this turn. It can be a short remark such as "Yes." that no model wrote down, or two people at once. If you know the words, give them a turn of their own.
- **word, small word:** the other models heard something else.

## How to decide

- Keep the words of the draft unless there is a reason to change them. That two others agree on other words is not enough by itself: on real calls the draft was still right more often than they were. Good reasons are: the other words fit the sentence better, the company's material spells it that way, or the draft makes no sense there.
- Read the sentences without a mark as well. About one word in a hundred is wrong there, because all models can agree on the same wrong spelling of a name, or on a wrong word that sounds alike.
- Never write something nobody said. If you cannot decide, keep the draft and put the place on your list for the reader.
- Where a silence took part of a word, the draft proves nothing. Choose the word that fits the sentences around it and the company's material, and put that place on your list as well.

## The text

- Leave out fillers ("uh", "um"), stutters and restarts ("it was, it was cold" becomes "it was cold"). Where speakers correct themselves, keep the corrected word: "a price of 20, sorry, 25 euros" becomes "a price of 25 euros".
- Keep everything else as it was said, grammar and contractions included. No summary, no better wording.
- A slip that the speaker does not correct stays in the text and goes on your list.
- If a corrected sentence starts with a word such as "And" or "But", keep that word.
- Numbers as digits: 250 million, 3.1 billion, 8%. "$50 million" when the speaker says dollars, "USD 70 million" when the speaker reads out the letters. "Q3 '24" for "Q3 24".
- Dates as spoken: "the 5th of May 2024", not "5 May 2024".
- Business areas and titles with the capitals the company uses. Hyphens as in the company's material, or else as most models write them.
- Give the speakers their names. A name is certain when somebody says it in the call or when it is in the material. Otherwise write the role, such as "Operator", or leave "Speaker 3".
- Check the turns too. The end of one turn and the start of the next can sit a few words off, and a short answer can be under the wrong speaker.
- A new paragraph where the speaker moves to a new subject, always at the end of a sentence.

```
# Jane Doe
Good morning, everyone, and welcome.

A second paragraph of the same turn.

# John Smith
Thank you, Jane.
```

A line that starts with `# ` opens a turn. A blank line ends a paragraph.

## If you can run commands

`WORK` is this folder.

- `tlab words WORK 12:31-12:36` shows what every model heard there. `--times --speakers` adds the times and the voice of each word.
- `tlab acoustics WORK 12:33.4-12:34.4` shows the sound in steps of 0.02 seconds. A level of 0 is digital silence.
- `tlab speakers WORK` lists the turns and the voices heard inside them.
- `tlab verify WORK` compares `final.txt` with all models and lists the words nobody heard, the words that were left out and the words that only one model backs. Every line needs a reason. Do this before you hand it over.
- `tlab docx WORK --title "TITLE"` makes the Word file. `tlab srt WORK` makes subtitles.

## What the reader needs from you

A short list with the text: the places you could not decide, with their times, the slips you kept, and what you corrected from the material.
