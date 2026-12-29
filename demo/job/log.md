# Log

Every command, in order. All paths are relative to the job folder. Line breaks inside the long `speakers` commands are not in the original.

Read first: `../manual/steps.md`, `../manual/house-style.md`, `../manual/gotchas.md`, `../call/lumavik-q3-2026-factsheet.md`, `tlab --help` and `tlab COMMAND --help` for all nine commands.

## Step 1: transcribe four times

```
ffprobe -hide_banner ../call/lumavik-q3-2026.mp3
```
6 minutes 8 seconds, stereo, 44.1 kHz.

```
tlab asr ../call/lumavik-q3-2026.mp3 work --prompt "Lumavik, Ingrid Dahl, Marcus Lindqvist, Helena Brandt, Tom Okafor, Harbour Street Research, Sara Whitfield, Calder Finch, Kestrana, Gdansk, Aalborg"
```
64 seconds for four passes: pk2 852 words, pk3 856, wv3 843, wtu 853. The names in the prompt come from the fact sheet.

## Step 2: read the material

```
tlab text ../call/platform-transcript.docx
```
Names misspelled (Lumovic, Dall, Okefer, Castrana). The labels do not fit the content: "Thank you, Marcus" stands under Marcus's own name. It has sentences the passes do not have. Treated as one more opinion.

```
tlab words work 00:00-01:35 01:35-02:55
tlab words work 02:50-04:40 04:40-06:10
```
Read all four passes from start to end, next to the platform text and the fact sheet. Noted for later: "the margin guidance is changed" (all four passes) contradicts the sentence before it and the fact sheet; "Okay." and "Right." in the middle of answers; "fourth year" against "fourth quarter" with "sorry" right after it. The platform differs alone in several places: "do see a risk", "under 20%", "1.42 billion", a margin of 14%, and the sentence "We are very pleased with this performance...", which no pass heard.

## Step 3: who speaks

```
tlab words work 00:20-00:30 01:32-01:44 02:44-03:08 03:20-03:32 03:36-04:36 04:36-04:58 05:00-05:06 05:12-05:28 05:42-06:08 --passes pk2 --times
```
Word times around the turn changes, to pick seed stretches that hold one voice only.

```
tlab speakers work --speaker "Ingrid Dahl=00:00-00:24.8" --speaker "Marcus Lindqvist=00:25.6-01:00"
  --speaker "Helena Brandt=01:40-02:50" --speaker "Tom Okafor=03:03.2-03:26.5"
  --speaker "Sara Whitfield=04:42.7-04:53.4"
```
First run with a few safe seeds. 18 turns. Marcus holds the whole stretch to 01:38 and answers the Poland question at 05:25, both against the platform. One fault: the end of Sara's question at 04:51 was given to Helena. "Okay." at 03:36 was not listed.

```
tlab speakers work --min 0.15 --speaker "Ingrid Dahl=00:00-00:24.8,02:53.6-03:02.4,04:36.9-04:42.2,05:52.4-06:07.7"
  --speaker "Marcus Lindqvist=00:25.6-01:36.5,03:27.2-03:36.3,03:37.4-03:54.5"
  --speaker "Helena Brandt=01:38.6-02:52.9,03:55.6-04:00.3,04:03.8-04:10.9,04:21.5-04:32.0"
  --speaker "Tom Okafor=03:03.2-03:26.5,04:11.6-04:20.8"
  --speaker "Sara Whitfield=04:42.7-04:53.4,05:15.9-05:24.5" | tee work/speakers2.txt
```
More seeds, and a lower limit for short stretches. Sara's question is now whole. The list shows a caller's voice at "Okay." (03:36), "Perfect. Thank you." (04:33) and "Right." (05:04).

```
tlab words work 01:36-01:40 03:34-03:39 03:59-04:23 04:32-04:36 04:49-04:55 05:02-05:07 05:24-05:30 05:44-05:52 --passes pk2 --times --speakers
```
Voice and margin per word at the turn changes. The last "Helena." at 01:36.9 is Marcus's (margin 8.6). "Perfect. Thank you." leans to Tom (2.2 and 3.3), then Ingrid is clear (16.6). "Okay." has a margin of only 0.4. "Right." leans to Sara (3.4).

## Step 4: where the passes disagree

```
rm work/speakers2.txt
tlab compare work --platform ../call/platform-transcript.docx
tlab compare work --platform ../call/platform-transcript.docx --all
```
27 regions, 14 of them without `--all`. Most are spellings of names. Real disputes: the opening of Marcus's turn, "Q1 27", and "fourth year" or "fourth quarter". The places where only the platform differs are not listed, so I took those from my reading.

## Step 6, brought forward: look at the odd places

```
tlab acoustics work 02:48.8-02:51.2
tlab words work 02:47-02:52 --times --speakers
tlab acoustics work 04:00.0-04:03.4
tlab words work 03:59.9-04:03.5 --times
```
Between "guidance is" and "changed" the energy is 0 for 0.74 seconds (169.56 to 170.28). The next word jumps in at full voice, with a pitch from its first frame, so the "ch" is missing. That is a cut, not a pause. At 04:00.7 Tom's voice takes over while Helena is still on her last word: an overlap.

```
tlab acoustics work 00:00.0-06:08.0 > ../acoustics_full.txt
mv ../acoustics_full.txt acoustics_full.txt
awk 'NR>1 && $1+0==$1 {t=$1;r=$2; if(r==0){ if(!z){z=1;s=t;b=p1" "p2" "p3} n=0; e=t } else { if(z){ z=0; pend=1; cnt=0; line=sprintf("%d:%05.2f-%d:%05.2f len %.2f before[%s] after[",int(s/60),s%60,int(e/60),e%60,e-s+0.02,b)} if(pend){cnt++; line=line" "r; if(cnt==4){print line" ]"; pend=0}} } p3=p2;p2=p1;p1=r}' acoustics_full.txt
```
The whole recording once, to list every stretch of digital silence. There are more than a hundred, since every pause in this recording is silent. Inside a sentence by a speaker in the room they last 0.30 seconds or less. The one at 02:49 is the only exception.

```
awk 'NR>1 && $1+0==$1 { if($2>=45 && $2<=100){ if(!n) s=$1; n++; e=$1 } else { if(n>=5) printf "%d:%05.2f (%.2f) ", int(s/60), s%60, n*0.02; n=0 } }' acoustics_full.txt
```
A search for the hiss of the phone line (energy 45 to 100 for 100 ms or more). It surrounds "Okay." at 03:36 and "Right." at 05:04, inside the answers of speakers in the room. So a caller says both. No other interjection turned up this way.

A short throwaway Python script, run on the same file, listed every run of 80 ms or more with energy above 300 where the leading voice is not the voice of the turn. It gave nothing new: "Okay.", "Right.", the overlap at 04:00.7 and scattered single syllables.

## Step 5: settle the disputes

```
tlab score work jobs.json
```
12 clips, 37 seconds.

- `third-quarter`: "The third quarter" beats "Our third quarter" by 1.5 to 1.8. Three of the free passes heard "Ah, the". A filler, left out.
- `q1-27`: "Q1 27" beats "Q1 2027" by 2.9 and 12.8. Written "Q1 '27".
- `margin-guidance`: "changed" beats "unchanged" by 2.2 and 5.1. The score can only judge what is in the recording, and here a part is missing.
- `usd-30`: "USD 30 million" wins by 4.4 or more. `usd-32`: "32 million dollars" wins by 6.8 or more. Two people, two figures, both kept.
- `fourth-quarter-overlap`: "fourth year" loses by 8 or more. The two models differ on "And is that, sorry": wv3 likes the sentence best without the restart, wtu with it.
- `fourth-only`: clip ends before the second voice. "Quarter" beats "year" by 10.1 and 7.1.
- `okay`, `right`: both words certain, by 7 or more.
- `organic`: "a little under 12%" wins; the platform's 20% loses by 9 or more. 403 against 361 is 11.6%, which fits.
- `poland-risk`: "do not see a risk" wins by 9.5 and 7.9 against the platform's "do see".
- `date`: split. wv3 prefers "9 February" by 0.7, wtu "the 9th of February" by 2.3. All four free passes have "the 9th of" or "the ninth of". Kept as spoken.

```
tlab score work jobs-2.json
```
5 clips, for what the first run left open.

- `tom-and`: clip starts at the overlap. All four free passes now hear "And is that", and "And" wins in both models.
- `guidance-short`, `after-the-gap`: "changed" wins again. Heard alone after the gap, pk2 writes "Ranged.", which fits a word without its "ch". A dead end for the score. Decided by the sentence and the fact sheet: "unchanged", flagged in the note.
- `american-order`: only the filler differs ("uh" or "ah"). Left out.
- `calder-finch`: the name from the fact sheet wins by 8 or more.

## Step 6 again: the short interjections

```
tlab acoustics work 03:36.0-03:37.7
tlab acoustics work 04:34.1-04:35.1 | tail -52
tlab acoustics work 02:12.0-02:12.4
tlab words work 02:08-02:13 --times
```
"Okay." stands between two silences with line hiss on both sides, and Marcus starts again at 03:37.6. "Thank you." at 04:34 has the same hiss, so it is still Tom's. "14, sorry, 15%" is in all four passes: a self-correction.

## Step 7: write the text, and the final voice step

Wrote `final.txt` by hand and `speakers-command.txt`, then ran the command in that file:

```
tlab speakers work --min 0.15 --speaker "Ingrid Dahl=00:00-00:24.8,02:53.6-03:02.4,04:36.9-04:42.2,05:52.4-06:07.7"
  --speaker "Marcus Lindqvist=00:25.6-01:36.5,03:27.2-03:36.2,03:37.6-03:54.5,05:25.4-05:46.9"
  --speaker "Helena Brandt=01:38.7-02:52.9,03:55.6-04:00.3,04:03.9-04:10.9,04:21.7-04:32.0,04:53.8-05:03.8,05:05.0-05:15.3"
  --speaker "Tom Okafor=03:03.4-03:26.4,04:11.6-04:20.8"
  --speaker "Sara Whitfield=04:42.8-04:53.4,05:16.0-05:24.6"
tlab words work 03:36-03:37.4 04:00.4-04:03 04:32.8-04:36 05:04-05:05 --passes pk2 --speakers
```
The same 18 turns and the same short stretches. The seeds leave out every place that was in doubt.

## Step 8: verify

```
tlab verify work final.txt
```
851 words, 5 heard by no pass.

- Heard by no pass: "Q1 '27" (notation), "Aalborg" (fact sheet; one pass has it at the second mention), "unchanged" (the gap at 02:49), "Sara" (fact sheet).
- Heard by both families and left out: "Olborg" and "Sarah" (spelling), "14, sorry" (self-correction), "changed" (the gap).
- Backed by one pass only: "Okafor" and "Aalborg", both from the fact sheet.

Every line has a reason. No second round was needed.

## Step 9: the Word file

```
tlab docx work final.txt final.docx --title "Lumavik Q3 2026"
tlab text final.docx
tlab compare work --platform ../call/platform-transcript.docx
rm acoustics_full.txt
```
23 turns, 842 words, each turn matched to the passes at 94 to 100%. Read the Word file back. Ran `compare` once more without `--all`, so that `work/regions.json` is the plain version.
