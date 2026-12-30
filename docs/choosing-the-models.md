# Choosing the models

Until version 1.2 the four passes were two versions of Parakeet and two of Whisper. Now they are Cohere Transcribe 2.0, Parakeet v3, Whisper large-v3 and Qwen3-ASR 1.7B. This page shows what that changed, measured on real calls.

The recordings are 22 stretches of about three minutes, each from another earnings call, of companies from ten countries: 63.5 minutes and 9,369 words. They come with a published transcript, from the open collection [Earnings-22](https://github.com/revdotcom/speech-datasets/tree/main/earnings22). The numbers are in `bench/results.json`, and [the benchmark's own page](../bench/README.md) says how they are counted and how to run it again.

## One model at a time

| Model | Word errors | Rate | Start of a word, middle error |
|---|---:|---:|---:|
| Qwen3-ASR 1.7B | 786 | 8.4% | borrowed |
| Cohere Transcribe 2.0 | 805 | 8.6% | 0.01 s |
| Parakeet Ultra | 880 | 9.4% | 0.08 s |
| Parakeet v3 | 968 | 10.3% | 0.08 s |
| Parakeet v2 | 1012 | 10.8% | 0.07 s |
| Whisper turbo | 1135 | 12.1% | 0.06 s |
| Whisper large-v3 | 1138 | 12.1% | 0.15 s |

Cohere Transcribe is the first pass, because it is as good as Qwen and places its words best. Qwen has no word times of its own. The speaker labels, the draft and the comparison all rest on the first pass.

## Four together

What counts is not the best model but the best four: a mistake that another pass does not make is a mistake you are shown.

| Set | Errors in the draft | Not in the list | Shared by all four | Places a minute |
|---|---:|---:|---:|---:|
| The four passes | 805 | 421 | 244 | 4.8 |
| Version 1.1: Parakeet v2 and v3, Whisper large-v3 and turbo | 1012 | 594 | 267 | 5.6 |
| Parakeet Ultra for v3 | 805 | 433 | 268 | 4.6 |
| Parakeet v2 for v3 | 805 | 447 | 289 | 5.8 |
| Whisper turbo for large-v3 | 805 | 430 | 257 | 4.8 |

- **Errors in the draft**: the errors of the first pass.
- **Not in the list**: those that `tlab compare` does not show without `--all`, because fewer than two other passes differ there.
- **Shared by all four**: those that no comparison can show.
- **Places a minute**: how long the list of `tlab compare` is, and so how much there is to listen to.

Cohere Transcribe, Parakeet v2, v3 and Ultra, Whisper large-v3 and turbo, and Qwen3-ASR make 35 possible sets of four. No other set shares fewer errors than the one the tool uses. Three come within one error of it, but with them the list has 6 to 7 places a minute instead of 5. Three others keep a few more errors in the list than ours does, 3 to 21 of them, and pay for it with 6 to 8 places a minute.

How sure is that? The calls differ a lot, so it is better to count calls than words. Against version 1.1:

- the draft is better in 16 calls and worse in 5.
- fewer errors stay out of the list in 14 calls, more in 3.
- fewer errors are shared by all four in 11 calls, more in 4.

So the gain is a better draft, and a shorter list that misses less. What all four get wrong became only a little less: you still need the company's material and your own reading for that.

The reason is that relatives make the same mistakes. The two Whispers have 70% of their errors in common, in the same words, and Parakeet v3 and Ultra about two thirds. Of the four passes, no two have more than 55% in common.

**Parakeet Ultra** makes fewer errors than v3 by itself, and yet it is the weaker partner: about half of its errors are the ones Cohere or Qwen makes too, against about four in ten for v3. With Ultra in the place of v3, more errors are shared in 11 calls and fewer in 3. That is why v3 stayed.

**Whisper turbo** in the place of large-v3 is nearly as good, at half the size and almost twice the speed. Large-v3 stayed because fewer errors are shared with it, in 8 calls against 2.

## Settling a dispute

`tlab score` asks two models how well each wording fits the audio. They used to be the two Whispers, now they are Whisper large-v3 and Qwen. On the real calls there are 362 places where the passes disagree and exactly one of the wordings is what was said. How often is it the one that is chosen?

| Choose the wording | Places | Right |
|---|---:|---:|
| with the best score from Whisper large-v3 | 362 | 59% |
| with the best score from Whisper turbo | 362 | 60% |
| with the best score from Qwen | 362 | 71% |
| that both Whispers choose, where they agree | 307 | 62% |
| that Whisper and Qwen choose, where they agree | 236 | 75% |
| the same, and each leads by 3 or more | 115 | 85% |
| that three passes heard, against one | 231 | 83% |
| that both scores and most passes choose | 167 | 84% |
| the same, and each score leads by 3 or more | 90 | 90% |

Four things follow, and [the steps](steps.md) use them:

- **A score is evidence, not a verdict.** Where it leads by less than 3, it is right about half the time, for Whisper and Qwen alike.
- **Two different models say more than two alike.** The two Whispers agree more often, and are wrong together more often.
- **Count the passes too.** Where both scores go against three passes, they were wrong in 9 of 13 places.
- **Where the scores differ, look closer.** Qwen was right in 63% of those places, Whisper in 29%.

## Giving the names

In everything above no model was told which names to expect. In a job you do that with `--prompt`, and Qwen uses them all through the call. With the names of each call given, it wrote 136 of the 150 names right, against 116 without. Its other words did not suffer: 770 errors in all, against 786. Cohere Transcribe got 109 of the names right, Parakeet v3 94 and Whisper large-v3 112.

That is why `tlab compare` lists such a place even if only Qwen differs. The names were taken from the published text, so all of them were really said. A list from the company's material also holds names that nobody says.

## What this does not show

- It is one kind of recording: English, earnings calls, telephone and webcast sound.
- The collection is public, so any of the makers may have trained on it.
- The published text has small errors of its own, and some real differences are only a matter of writing. No model can reach zero, and what counts is the difference between them.
