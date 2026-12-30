# Log of the job

Everything was run in the job folder, with the recording and the company's material in `../call`. The manual was read first, all three files. The recording was not played: every decision rests on the four passes, the platform's file, the fact sheet and what the tool prints.

The four passes are called `co2`, `pk3`, `wv3` and `qw3`. The platform's file is `pl`. The commands are in the order they were run. Left out are only those that listed files, looked at how busy the computer was, or cleaned up.

## Read the material

```
cat ../call/lumavik-q3-2026-factsheet.md
```

Five speakers with their roles, the key figures, the purchase of Kestrana, the plant in Aalborg, the outlook and the date of the next report. These became the list of names for the four passes.

```
tlab text ../call/platform-transcript.docx
```

Eighteen turns. A backlog of 1.42 billion and a margin of 14% contradict the fact sheet, and so does organic growth of a little under 20%: the sheet's own figures give 11.6%. Two long turns look swapped, from 01:01 and from 01:38: the second has the name of Marcus on it and begins with "Thank you, Marcus."

```
tlab --help
for c in text asr speakers compare score words acoustics verify docx; do echo "=================== $c"; tlab $c --help; done
```

The options of every command. The loop stopped at `asr`: its help page waited in the queue for some minutes, because another job was using the models.

```
for c in speakers compare words acoustics verify docx; do echo "=================== $c"; tlab $c --help; done
```

The help pages of the light commands come at once, so they were read while the first loop waited.

## Transcribe four times

```
tlab asr ../call/lumavik-q3-2026.mp3 work --prompt "Lumavik, Kestrana, Gdansk, Aalborg, Ingrid Dahl, Marcus Lindqvist, Helena Brandt, Tom Okafor, Sara Whitfield, Harbour Street Research, Calder Finch, Systems, Service, EBITDA"
```

Four passes over 6.1 minutes: 859, 856, 841 and 892 words. The prompt holds only names and terms from the fact sheet.

```
cat work/draft.txt
```

The first pass as plain text. It already reads well, with some names spelt by ear (Lumavic, Olborg, Colder Finch).

```
tlab words work 00:00-01:40 --passes co2 --times
```

The first pass with the time of every word, to choose stretches that hold one voice only.

```
tlab words work 00:00-01:02 01:02-01:40 01:40-02:56 02:56-04:36 04:36-06:10
```

All four passes next to each other, read from start to end with the fact sheet beside them. Every figure that is on the sheet agrees with it. One sentence does not: at 02:49 all four passes, and the platform, hear that the margin guidance "is changed", right after "stays where it was".

```
tlab words work 01:36-04:12 --passes co2 --times
```

```
tlab words work 04:10-06:10 --passes co2 --times
```

The rest of the word times. Three short remarks sit inside long answers: "Okay." at 03:36, a question at 04:00 and "Right." at 05:04.

## Find out who speaks

```
tlab speakers work --speaker "Ingrid Dahl=00:01-00:24" --speaker "Marcus Lindqvist=00:32-01:00" --speaker "Helena Brandt=01:40-02:20" --speaker "Tom Okafor=03:03-03:26" --speaker "Sara Whitfield=04:44-04:53"
```

One safe stretch each gives 18 turns. The platform had given the second half of the CEO's presentation to the CFO, the CFO's presentation to the CEO, and the CEO's answer on Poland (05:25) to the CFO. "Perfect. Thank you." at 04:33 is listed as a caller's voice inside the CFO's turn.

```
cp work/speakers.json speakers-first-run.json
```

The first result, kept for comparison.

```
tlab words work 01:34-01:40 03:03-03:27 03:34-03:39 03:54-04:36 --passes co2 --speakers
```

The pitch of Tom Okafor's line reads 0 for most words. "Okay." has no pitch either, but its margin is only 0.5, and for Sara Whitfield: not settled yet.

```
tlab words work 04:40-05:52 --passes co2 --speakers
```

Sara Whitfield's line does show a pitch, around 200 Hz. "Right." is hers: margin 3.0, pitch 262 Hz. The answer on Poland is Marcus Lindqvist from the first word to the last.

```
tlab speakers work --speaker "Ingrid Dahl=00:01-00:24,02:54-03:02,04:36-04:42,05:51-06:07" --speaker "Marcus Lindqvist=00:26-01:36,03:28-03:36,03:38-03:54,05:26-05:46" --speaker "Helena Brandt=01:39-02:52,03:55-04:00,04:04-04:10,04:22-04:31,04:54-05:03,05:05-05:15" --speaker "Tom Okafor=03:03-03:26,04:12-04:20" --speaker "Sara Whitfield=04:43-04:53,05:16-05:24,05:48-05:50" --min 0.15
```

Longer stretches, chosen from the first result, that leave out 03:36, 04:00, 04:33 and 05:04, where a second voice may sit. The same 18 turns, and the list of interjections now holds "Okay.", "Perfect.", "Thank you." and "Right.".

```
tlab words work 01:35-01:40 03:34.5-03:39 03:59.5-04:05 04:10.5-04:13 04:30.5-04:37 05:03-05:06 05:46-05:52 --passes co2 --speakers
```

"Okay." now leans to Tom Okafor (1.4), "Perfect. Thank you." is his too (2.6 to 4.0), and "Right." stays with Sara Whitfield (4.7). The margins are small, so a second witness was wanted: the hiss of the phone lines, further down. The "Helena." at 01:36 is Marcus Lindqvist handing over (9.0).

## See where the passes disagree

```
tlab compare work --platform ../call/platform-transcript.docx
```

15 places shown out of 51. Most are spellings of names. The real questions: the year after "Q1" (01:15), the end of the sentence at 04:00, and the form of the date (06:02).

```
tlab compare work --platform ../call/platform-transcript.docx --all
```

70 places. A few lines of Python over `regions.json` listed the 21 where only the platform differs, and all four passes stand against it: 1.42 for 1.24 billion, 20% for 12%, "we do see a risk" without the "not", an invented sentence at 00:41, two remarks missing. Nothing was taken from that file.

```
tlab compare work --platform ../call/platform-transcript.docx > /dev/null
```

Run again to see what is saved: `regions.json` holds 51 places without `--all` and 70 with it. The full list is the one to leave behind, so that run was repeated at the end.

## Look closer at one silence

```
tlab words work 02:43-02:53 --times --speakers
```

"Changed" has a low confidence in three of the four passes (0.43 to 0.58). In the first pass it starts more than a second after "is".

```
tlab acoustics work 02:48.9-02:51.0
```

The level reads 0 from 02:49.56 for 0.74 s, and then "changed" starts at once at full level. Together with the contradiction these are the manual's three signs of a lost syllable. Decision: "unchanged", which is also on the fact sheet, flagged in the note.

## Search the whole call for the same fault

```
tlab acoustics work 00:00-06:08 > acoustics-all.txt
```

No pass can point to a sound that is missing, so the whole call was printed: 18,400 rows, one per 20 ms.

```
python3 -I scan.py
```

A short script over that table, shown at the end of this log. It was first typed straight into the terminal in pieces, the last one (other voices) after the final text was written. Then it was tidied into one file, which stopped once on a wrong key name, and run again. Results:

- Only one gap of 0.3 s or more sits inside a sentence, the one at 02:49. The other line it prints, at 04:10, is a change of speaker where the pass left out the full stop. The first version printed all 136 silences, and they were read one by one: the others are at a sentence end, a comma or a change of speaker, or are 0.24 s or shorter.
- No sound is left that is not part of a word: the six places are the "percent" after a figure and one figure read out in full.
- Before a silence the voices in the room read 16 to 27, the two callers 66 to 78. Hiss tells a caller from the room.
- Another voice leads inside a turn only at the three remarks already found. Two more lines, at 04:15 and 05:25, are short wobbles inside one person's sentence.

## Look closer at two voices at once

```
tlab words work 03:59-04:04.5 --times
```

Four passes, four readings: "in the fourth. And is that sorry?", "in the fourth year. Is that sorry?", "in the fourth quarter. And is that, sorry," and "in the fourth quarter. Sorry,".

```
tlab acoustics work 04:00.1-04:02.6
```

The shape of "is that" shows twice, from 04:00.82 and from 04:01.92, so the question was started twice. In the 0.14 s before the first one no voice leads by more than 3.3: two people speak at once.

```
tlab words work 01:14-01:18.5 01:23-01:27 03:22-03:25 --times
```

At 01:15 one pass writes "Q1 27", three write "Q127". At 01:24 all four hear "40 large units", with no room for another word. At 03:22 "USD" takes about a second: three letters read out.

```
tlab acoustics work 01:14.9-01:17.4
```

After "Q1" there are four syllables in 0.8 s: "twenty-seven", not "twenty twenty-seven".

```
tlab acoustics work 02:02.4-02:03.0
tlab acoustics work 04:56.5-04:57.2
tlab acoustics work 03:05.1-03:05.3
tlab acoustics work 04:13.1-04:13.4
tlab acoustics work 04:18.3-04:18.7
```

The same words where nobody else speaks. Helena Brandt's "quarter" has margins of mostly 5 to 10, and Tom Okafor's "And" lasts 0.10 to 0.14 s. So an "And" fits exactly in the unclear stretch at 04:00.7, on top of "quarter".

## Score the disputes

```
python3 -I -m json.tool jobs.json > /dev/null && echo "jobs.json is valid"
tlab score work jobs.json
```

Eight clips. The table shows which wording each score put first, and by how much. Where two people talk at once, the place was scored up to the second voice, from the second voice, and as a whole.

| Place | In dispute | Score `wv3` | Score `qw3` | Decision |
|---|---|---|---|---|
| 00:28 | "Uh, the" or "Our" third quarter | "Uh, the", by 2.3 | "Uh, the", by 10.7 | "The third quarter": the filler goes |
| 01:15 | "Q1 27" or "Q1 2027" | "Q1 27", by 3.4 | "Q1 27", by 5.8 | Q1 '27 |
| 01:24 | with or without "more" | without, by 15.0 | without, by 26.8 | as spoken: "about 40 large units" |
| 02:49 | "changed" or "unchanged" | "changed", by 4.1 | "changed", by 8.1 | "unchanged": the sound is missing, so the score does not count |
| 04:00, up to the second voice | "fourth quarter", "fourth year" or "fourth" | "fourth quarter", by 3.4 | "fourth", by 3.0 | open: this clip cuts the word short |
| 04:00, from the second voice | with or without "And" | with, by 2.3 | with, by 4.9 | "And" was said |
| 04:00, as a whole | five readings | "fourth quarter" in the first three | "fourth quarter" in the first | "the fourth quarter" |
| 06:02 | "the 9th of February" or "9 February" | "9 February", by 1.4 | "the 9th of", by 10.1 | as spoken: all four free transcriptions write "the ninth of" |

One score was not followed. For the whole exchange both put the reading without the first "And is that" on top, `wv3` by 0.3 and `qw3` by 8.6. But the acoustics show "is that" twice, and from the second voice on all four free transcriptions write "And is that sorry?".

## Write the final text and check it

`final.txt` was written by hand, with `work/draft.txt` beside it.

```
tlab verify work final.txt
```

One word that no pass heard: "unchanged". Left out although two passes heard it: a stutter (00:37), "14, sorry" (02:09), "changed", "dollars" (now a sign), and Olborg, Harbor and Sarah, which have the company's spelling. Backed by one pass only: Q1 '27, Sara and the 9th, all three a matter of notation. Every line has a reason.

```
tlab acoustics work 03:36.3-03:37.7
```

Hiss of about 60 to 80 before and after "Okay.", so a caller said it, and there is no pitch: Tom Okafor, whose question is being answered.

```
tlab acoustics work 05:03.9-05:05.1
```

The same hiss around "Right.", and a pitch of 237 to 271 Hz: Sara Whitfield.

## Build the Word file

```
tlab docx work final.txt final.docx --title "Lumavik Q3 2026"
```

23 turns. All match the passes at 100%, except the one with "unchanged" at 99%.

```
tlab text final.docx
```

The file reads back as written, with the right name and time on every turn.

```
unzip -p final.docx docProps/core.xml
```

The properties hold the title and no names.

```
tlab compare work --platform ../call/platform-transcript.docx --all
```

The full list once more, so that `regions.json` is left with all 70 places.

## Test the weakest argument

The "And" at 04:00 rested on a clip that starts inside the word "quarter". A "quarter" cut in half might be heard as "And" by itself, so a second jobs file tests that.

```
python3 -I -m json.tool jobs-2.json > /dev/null && echo "jobs-2.json is valid"
tlab score work jobs-2.json
```

- Two other places where Helena Brandt says "quarter", cut in the same way: none of the eight free transcriptions writes "And", and no score prefers it.
- The question from 04:00.82, just after the unclear stretch: all four write "Is that sorry?", now without "And", and both scores agree (by 2.5 and 4.2).
- The exchange from 03:55 as a whole: `wv3` puts the chosen reading first, by 2.6. `qw3` puts it last, 7.1 behind the reading that leaves out the first try.
- So the "And" lies in the 0.16 s before 04:00.82, on top of "quarter". The text stays as it was, and the place is flagged in the note as a close one.

## The helper script

`scan.py`, run in the job folder:

```python
import json, re

rows = []
for line in open("acoustics-all.txt"):
    m = re.match(r"\s*(\d+\.\d+)\s+(\d+)\s+(\d+)\s+(.{10})\s*([+-]\d+\.\d+)", line)
    if m:
        rows.append((float(m[1]), int(m[2]), m[4].strip(), float(m[5])))
words = json.load(open("work/pass_co2.json"))["words"]
turns = json.load(open("work/speakers.json"))["turns"]
clock = lambda t: "%02d:%05.2f" % (t // 60, t % 60)


def runs(test):
    start = None
    for i, row in enumerate(rows + [None]):
        hit = row is not None and test(i, row)
        if hit and start is None:
            start = i
        elif not hit and start is not None:
            yield start, i
            start = None


print("gaps of 0.3 s or more inside a sentence of the first pass")
for a, b in runs(lambda i, r: r[1] == 0):
    before = [w["w"] for w in words if w["s"] < rows[a][0] + 0.03][-3:]
    after = [w["w"] for w in words if w["s"] >= rows[a][0] + 0.03][:1]
    if (b - a) * 0.02 >= 0.3 and before and after and before[-1][-1] not in ".?,!":
        print(clock(rows[a][0]), "%.2f s" % ((b - a) * 0.02), " ".join(before), "|", after[0], "| levels after", [r[1] for r in rows[b:b + 3]])

print("sound outside every word of the first pass, 0.12 s or more")
covered = {i for w in words for i in range(int((w["s"] - 0.04) * 50), int((w["e"] + 0.06) * 50) + 2)}
for a, b in runs(lambda i, r: r[1] > 150 and i not in covered):
    if (b - a) * 0.02 >= 0.12:
        print(clock(rows[a][0]), "%.2f s" % ((b - a) * 0.02), "after", [w["w"] for w in words if w["s"] < rows[a][0]][-1])

print("median level in the last 0.08 s before each silence, per turn")
for t in turns:
    tail = [r[1] for a, b in runs(lambda i, r: r[1] == 0) if t["s"] < rows[a][0] < t["e"] for r in rows[a - 4:a - 1]]
    if tail:
        print(clock(t["s"]), t["sp"], sorted(tail)[len(tail) // 2])

print("another voice leads for 0.15 s or more inside a turn, with sound")
for t in turns:
    for a, b in runs(lambda i, r: t["s"] <= r[0] < t["e"] and r[1] > 200 and not t["sp"].startswith(r[2])):
        if (b - a) * 0.02 >= 0.15:
            print(clock(rows[a][0]), "%.2f s" % ((b - a) * 0.02), "in", t["sp"], "leads", sorted({r[2] for r in rows[a:b]}))
```
