# Choosing the models

Four speech models write your call down, each on its own. This page says what each of them is and why it is in, and then what was measured.

## The models in short

| Model | Made by | Download | Why it is in |
|---|---|---:|---|
| **Cohere Transcribe 2.0** | Cohere | 2.6 GB | It writes the draft. No other model tried here makes fewer mistakes on long calls, and it knows best when each word was said |
| **Parakeet v3** | NVIDIA | 2.5 GB | It is the fastest, and it is built differently from the others, so it makes other mistakes |
| **Whisper large-v3** | OpenAI | 3.1 GB | It makes more mistakes, but few of them are the ones the others make. It knows about a hundred languages, so it writes the draft where Cohere Transcribe does not know the language |
| **Qwen3-ASR 1.7B** | Alibaba | 2.5 GB | It is nearly as good as Cohere Transcribe, and you can tell it which names to expect |
| **Edda v0.2 large** | Alexandra Institute | 3.1 GB | It checks the draft of a Danish call, in the place of Cohere Transcribe, which does not know Danish |
| **Nemotron 3 Diarization** | NVIDIA | 0.2 GB | It hears who speaks when |
| **ECAPA** | SpeechBrain | 0.04 GB | It compares voices, so one person keeps one name through the whole call |

**Why four.** One model does not tell you where it is wrong. Where four agree, the words are nearly always right. Where they differ, you listen. So what counts is not the best model, but four good ones that make different mistakes. That is why they come from four makers.

**Why Edda for Danish.** Danish is a small language for the large makers, and their models make many mistakes in it. Edda is a Whisper that was trained further on 2,600 hours of Danish speech. On Danish sentences read aloud it makes 8 mistakes in every hundred words, where Whisper makes 15, Parakeet 21 and Qwen 22. So it takes the place of Cohere Transcribe, but it does not write the draft. In free speech it leaves out most full stops, and the English words in Danish business talk give it trouble. Whisper writes a text you can read, and Edda says where to doubt it.

All of them are free to use, and all run on your own Mac.

The rest of this page is the evidence. The numbers are in `bench/results.json` and `bench/speakers.json`, and [the benchmark's own page](../bench/README.md) says how they are counted and how to run it again.

## One model at a time

There are two sets of recordings, both from [Earnings-22](https://github.com/revdotcom/speech-datasets/tree/main/earnings22), an open collection of earnings calls:

- **22 calls**: stretches of about three minutes, each from another company, from ten countries. 63.5 minutes and 9,369 words. The published text has mistakes of its own, so every model looks worse here than it is.
- **Six long recordings** of 15 to 22 minutes whose text [was corrected by hand](https://huggingface.co/datasets/ArtificialAnalysis/Earnings22-Cleaned-AA). 115 minutes and 15,401 words. These show the real size of the errors.

| Model | Errors in the 22 calls | Errors in the six long recordings | Start of a word, middle error |
|---|---:|---:|---:|
| Cohere Transcribe 2.0 | 8.6% | 4.5% | 0.01 s |
| Qwen3-ASR 1.7B | 8.4% | 5.7% | borrowed |
| Parakeet v3 | 9.5% | 6.9% | 0.08 s |
| Whisper large-v3 | 12.1% | 9.8% | 0.15 s |
| Parakeet Ultra | 9.5% | not measured | 0.08 s |
| Parakeet v2 | 11.0% | not measured | 0.06 s |
| Whisper turbo | 12.1% | not measured | 0.06 s |

An error is a wrong, a missing or an extra word. Fillers do not count, but a word that was said twice and written once does.

Cohere Transcribe is the first pass. On the short stretches Qwen is as good, on the long recordings Cohere is better, and Qwen has no word times of its own. The speaker labels, the draft and the comparison all rest on the first pass.

**Parakeet** has to be fed in small pieces. With pieces of 30 seconds it makes 6.9 errors in a hundred words on the long recordings. In chunks of two minutes with an overlap, close to what its library suggests, it made 14.8: now and then it left out half a minute of speech.

## Four together

A mistake that another pass does not make is a mistake you are shown.

| Set | Errors in the draft | Shared by all four | Fewer than two others differ | Places a minute |
|---|---:|---:|---:|---:|
| The four passes | 805 | 242 | 437 | 4.5 |
| Version 1.1: Parakeet v2 and v3, Whisper large-v3 and turbo | 1035 | 247 | 523 | 6.7 |
| Parakeet Ultra for v3 | 805 | 265 | 441 | 4.5 |
| Parakeet v2 for v3 | 805 | 267 | 438 | 5.5 |
| Whisper turbo for large-v3 | 805 | 251 | 446 | 4.6 |

- **Errors in the draft**: the errors of the first pass in the 22 calls.
- **Shared by all four**: those that no comparison can show.
- **Fewer than two others differ**: those that are missed if you only look where two passes or more differ from the draft.
- **Places a minute**: how many places there are where two or more differ, and so how much there is to listen to.

Cohere Transcribe, Parakeet v2, v3 and Ultra, Whisper large-v3 and turbo, and Qwen3-ASR make 35 possible sets of four. Three of them share a few errors fewer than ours, 233 to 238. All three do without Cohere Transcribe. Qwen then has to write the draft, which makes more errors on long recordings, and there are 6.2 to 6.8 places a minute to look at instead of 4.5.

How sure is that? The calls differ a lot, so it is better to count calls than words. Against version 1.1:

- the draft is better in 19 calls and worse in 3.
- fewer errors are shared by all four in 9 calls, more in 6.
- fewer errors are left where only one other differs, or none, in 11 calls, more in 9.

So the gain is a better draft and a shorter list. What all four get wrong stayed about the same.

How much is that? In the six long recordings all four agree on 13,543 words, and 133 of those are wrong, about one in a hundred. Most of them are small words, and slips of the speaker that every model puts right by itself. Some are names. No list can show you these. For them you need the company's material and your own reading.

Relatives make the same mistakes. The two Whispers have 70% of their errors in common, in the same words, and Parakeet v3 and Ultra 65%. Of the four passes, no two have more than 55% in common.

**Parakeet Ultra** makes as many errors as v3 by itself, 890 and 888, but it is the weaker partner: with Ultra in the place of v3, more errors are shared in 12 calls and fewer in 3. That is why v3 stayed.

**Whisper turbo** in the place of large-v3 is nearly as good, at half the size and almost twice the speed. Large-v3 stayed because fewer errors are shared with it, in 7 calls against 2.

## The list

Which places deserve your time? The first rule was: where two or more passes differ from the draft. That left out too much. Parakeet or Qwen alone is right often enough to be worth a look, Whisper alone is not. So `tlab` now marks a place when two passes differ, or Parakeet alone, or Qwen alone.

Alone against the draft, Parakeet was right in 29% of the places, Qwen in 28% and Whisper in 10%.

The draft of the six long recordings has 700 errors. In 394 of them another pass has the right words. Of those, 387 get a mark, 98%. With the first rule it was 303, 77%. The price is that there is more to listen to: 470 places in an hour instead of 284. That is why the page of `tlab edit` starts with the numbers, the names and every "not", and leaves the small words for last. In the 22 calls, 284 of 323 get a mark.

## Settling a dispute

`tlab score` asks Whisper and Qwen how well each wording fits the audio. In the 22 calls there are 359 places where the passes disagree and exactly one of the wordings is what was said. How often is it the one that is chosen?

| Choose the wording | Places | Right |
|---|---:|---:|
| of the draft | 359 | 73% |
| with the best score from Whisper large-v3 | 359 | 60% |
| with the best score from Whisper turbo | 359 | 59% |
| with the best score from Qwen | 359 | 71% |
| that both Whispers choose, where they agree | 298 | 62% |
| that Whisper and Qwen choose, where they agree | 237 | 75% |
| the same, and each leads by 3 or more | 113 | 84% |
| that three passes heard, against one | 240 | 82% |
| that both scores and most passes choose | 177 | 83% |
| the same, and each score leads by 3 or more | 96 | 90% |

What follows from it, and what [the steps](steps.md) build on:

- **Keep the draft, unless you hear something else.** It is right in 73% of these places. Where a rule in the table does better, it mostly chose the draft as well.
- **Votes against the draft settle nothing.** Where two other passes agree on other words, they were right in 34 of 79 places, and the draft in 42. With both scores on their side it was 12 of 26, and the draft 13. These are the places to listen to.
- **The scores tell how sure the draft is.** Where both choose it, it is right in 84% of the places. Where both choose other words, it is right in 25 of 55, and the other words in 24. Where the two disagree, they cancel each other out: the draft is right in 84 of those 122 places, more often than either choice.
- **A score that leads by less than 3 says nothing.** It is right about half the time, 48% for Whisper and 52% for Qwen.
- **Two different models say more than two alike.** The two Whispers agree more often, and are wrong together more often.

## Who speaks

| Calls | Words with the right voice |
|---|---:|
| Six calls, on which the setting was chosen | 98.6% |
| Six other calls | 98.3% |

The calls were 41 to 105 minutes long, with up to 20 voices. Nobody marked anything beforehand. The setting was chosen on the first six, so the second six are the fair test.

The published text often gives one person a new number later in the call. Two numbers may therefore stand for one voice here, as long as they do not speak in the same part of the call. If the tool gave one name to two people who never speak near each other, this count would not notice.

## Danish

| Model | Errors in Danish |
|---|---:|
| Edda v0.2 large | 7.6% |
| Whisper large-v3 | 14.8% |
| Parakeet v3 | 20.6% |
| Qwen3-ASR 1.7B | 21.6% |

These are the first 150 clips from the Danish test part of [FLEURS](https://huggingface.co/datasets/google/fleurs), sentences that people read aloud, joined into one recording of 31 minutes with 3,177 words.

Whisper writes the draft, and it has 470 errors. In 374 of them another model has the right words. Of those, 364 get a mark, 97%.

The rule for a mark is a simpler one than in English: Edda heard something else than Whisper. Parakeet and Qwen are wrong too often in Danish to raise the alarm, but the mark shows what they heard. That makes 573 places in an hour. A mark wherever two models differ would find 369 of the errors, at 688 places in an hour.

Expect more work with a real Danish call than these numbers suggest. In conversations, Edda's makers [count](https://huggingface.co/danish-foundation-models/edda-v0.2-large) about 16 errors in a hundred words.

## Giving the names

In everything above no model was told which names to expect. In a job you do that with `--material` or `--prompt`, and Qwen uses them all through the call. With the names of each call given, it wrote 136 of the 150 names right, against 116 without. Its other words did not suffer: 770 errors in all, against 786. Cohere Transcribe got 109 of the names right, Parakeet v3 97 and Whisper large-v3 112.

A list from the company's material also holds names that nobody says. So each call was done once more with about 100 names from the other calls mixed in: 127 of 150 names right, 751 errors in all, and 2 words written that came from the list and that nobody said.

That is why a place gets a mark when a pass wrote a name you gave, even if only that one differs.

## What this does not show

- It is one kind of recording: English, earnings calls, telephone and webcast sound. The Danish is read aloud, not a conversation.
- The collections are public, so any of the makers may have trained on them. Edda was trained on other clips from the Danish one.
- The published text of the 22 calls has mistakes of its own, and some real differences are only a matter of writing. No model can reach zero there, and what counts is the difference between them.
