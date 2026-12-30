# Feedback on the manual

The manual was enough to finish the job without looking anywhere else. These are the places where it was unclear, wrong or missing something, the most important first.

## A missing sound cannot be found with the steps as written

`steps.md`, "See where the passes disagree": "Where all four agree, the text is usually right, with two exceptions that no comparison can show: a name they all spell the same wrong way, and a sound the recording does not hold."

No step says how to look for the second exception. `tlab acoustics` can confirm a suspicion, but its help page says to keep the span short, so it does not search. In this call I noticed the place because the sentence contradicts the one before it. To make sure that it was the only one, I ran `tlab acoustics` over the whole call, which works well, and wrote a script that lists the long gaps inside a sentence. An option of the tool that does this, or one line saying that a long span is fine, would close the hole.

## The rule for scores comes before its most important exception

`steps.md`, "Settle the disputes against the audio": "Both scores and most of the passes choose the same wording: take it."

At 02:49 all four passes, the platform and both scores choose "changed", so this rule alone gives a word that goes against both the sentence before it and the fact sheet. The exception ("If a sound is missing, the wording without it wins, right or wrong") follows further down. It would be safer to put the look at `tlab acoustics` before the rule.

## Two voices at once

`steps.md`, same section: "Where two people talk at once, score the place twice: one clip that ends before the second voice, and one that starts at it."

- When the disputed word is itself under the second voice, the first clip cuts it in half and the second starts with half a word. A third clip over the whole exchange was needed.
- Half a word at the start of a clip could be heard as another word. A control helped: the same word by the same speaker elsewhere, cut in the same way.
- The manual does not say how to find the point where the second voice starts. In `tlab acoustics` it is where the margin drops to about zero.

## What the second list of verify leaves out

`steps.md`, "Check the final text against the passes": "words that the first two passes both heard and you left out. Each must be a filler, a restart or a self-correction."

- Fillers are not in the list at all. Both passes wrote "uh" or "um" at 01:17, 03:07, 03:45, 04:45 and 05:42.
- The dropped "is that, sorry" at 04:01 is not in the list, though both passes wrote it. The words next to it changed as well, which may be the reason. So a word can be left out without showing up here.
- Words replaced by the company's spelling (Olborg, Harbor, Sarah) or by a sign ("dollars") are in the list. The sentence does not mention them.

## The third list of verify is not only close calls

`steps.md`, same section: "words that only one pass backs. These are the close calls."

All three lines here were spelling or notation: "q1 27" against "q127", "sara" against "sarah", "9th" against "ninth".

## What compare saves

`steps.md`, "See where the passes disagree", does not say that the command writes `regions.json`, nor that `--all` changes what is in it. Here it held 51 places without `--all` and 70 with it, and the places where only the platform differs are saved only with `--all`. The last line on the screen counts 51 regions while 15 are shown, without saying that the others are hidden.

## Finding out who speaks

`steps.md`, "Find out who speaks":

- "the short stretches where another voice takes over inside a turn": a caller's remark was listed twice, once under each caller, without a margin. The manual could say that `tlab words --speakers` shows who leads.
- "Give each speaker one or more stretches": it is not clear whether the times may have decimals, as they do for `score` and `acoustics`. I kept to whole seconds.
- "It prints the median pitch per speaker": for one caller the pitch was 0 for most words, so the printed 134 Hz rests on a few words only. The turns of that same caller show 131, 183 and 175 Hz, which looks like more than one person. A pointer to the gotcha about narrow phone lines would help here.

## Hiss on phone lines

`gotchas.md`: "Hiss just before and just after a one-word remark shows that a caller made it, also when the voice models cannot tell."

This was the most useful line in the manual. Two additions: an example of the levels (here 16 to 27 for the voices in the room just before a silence, 66 to 78 for the callers), and that hiss does not tell one caller from another. For that, the pitch or the sense of the exchange is needed.

## Smaller points

- `house-style.md`: "If the second try leaves out a word the sentence needs, keep that word". The example keeps "But", which the sentence does not strictly need. The same case came up here with "And", and I followed the example. "Keep a first word such as But or And" would be clearer.
- `house-style.md` says nothing about hyphens (book-to-bill, follow-up, top-up) or about words that can be written in two ways (startup, capex). I followed most of the passes.
- `steps.md`: "`prompt` is the sentence before the clip". When a clip starts in the middle of a sentence, I gave the first part of that sentence. One line on this would help.
- `steps.md`, "Transcribe four times", does not say that `asr` and `score` wait while another job uses the models. The help page of `asr` waits too, for minutes, which looks like a fault.
