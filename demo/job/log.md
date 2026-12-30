# Log of job A: Lumavik, third quarter of 2026

Every command, in the order it was run, from the job folder. The recording, the platform's transcript and the company's fact sheet are in `../call`. Left out are the loops that only waited for a command in the background to end, the commands that wrote the text files next to this log, and a search of the finished files for personal paths, which found none.

The tool calls the four models `co2`, `pk3`, `wv3` and `qw3`. `co2` gives the draft.

## Read the material

```
which ffmpeg; tlab --help; for c in asr text words acoustics compare score verify docx srt page speakers edit; do echo "=== $c"; tlab $c --help; done
```

The list of commands and the options of each. The browser page (`edit`) is not available here, so the work goes from `worksheet.md` to `final.txt` by hand. `--material` names .pdf, .pptx, .docx and .txt, and the fact sheet is an .md file. The output of `asr` has to show whether it was read.

```
cat ../call/lumavik-q3-2026-factsheet.md
```

The five people on the call, the figures of the quarter, the guidance and the date of the next report. The names to look for: Ingrid Dahl, Marcus Lindqvist, Helena Brandt, Tom Okafor of Harbour Street Research, Sara Whitfield of Calder Finch, Kestrana, Gdansk, Aalborg, and the business areas Systems and Service.

```
tlab text ../call/platform-transcript.docx
```

The platform's transcript misspells most of the names and contradicts itself: a backlog of 1.42 billion in one turn and 1.24 billion in another, and a margin range that "stays where it was, so the margin guidance is changed". The turn that ends with "Helena will come back to that" is under Helena's own name. It is one more opinion, not a starting text.

```
ffprobe -hide_banner ../call/lumavik-q3-2026.mp3 2>&1 | grep -E "Duration|Stream|title|artist|comment"
```

Six minutes and eight seconds, stereo, 44.1 kHz.

## Transcribe

```
tlab asr ../call/lumavik-q3-2026.mp3 work --material ../call/lumavik-q3-2026-factsheet.md | tee asr.txt
```

30 names from the material, so the .md file was read. The four models wrote 859, 853, 843 and 866 words, the tool found five voices, and the worksheet has 21 places to check. Five voices fit the five names on the fact sheet.

```
cat work/instructions.md
```

```
cat work/worksheet.md
```

```
cat work/draft.txt
```

Of the 21 marks, 11 are names, 2 numbers, 2 silences, 2 other voices, 2 words and 2 small words. The fact sheet settles all the names. Mark 9 is the one that matters most: "The margin range of 14 to 15% stays where it was. So the margin guidance is [no sound at all for 0.8 s] changed."

## Look at every difference

```
tlab compare work --all
```

26 places where any model differs, 9 of them from `wv3` alone. Those 9 are "Castrana" twice, "past" for "passed", an "Our" for a filler, a currency sign three times where the others write the word, and two places where `wv3` skipped words. None of them is better than the draft.

```
tlab words work 00:00-01:02
```

`wv3` and `qw3` write Lumavik, but they were given the name. "Lumavic" and "Lumovic" from the other two sound like it, so the fact sheet's spelling goes in. "And we, we saw growth" is a stutter and becomes "and we saw growth". The "Ah", "Uh" or "Our" before "the third quarter" is a filler.

```
tlab words work 01:00-01:39 01:38-02:54
```

All four agree on every figure, and every figure agrees with the fact sheet. "Q1 27" becomes Q1 '27. "A margin of 14, sorry, 15%" becomes "a margin of 15%", and 15% is on the fact sheet.

```
tlab words work 02:53-04:12 04:10-05:05 05:03-06:08
```

At 04:00 the models part: "in the fourth", "in the fourth year", "in the fourth quarter". All four write "USD 30 million" for the analyst and dollars for the CFO, so the text has USD 30 million and $32 million.

## The margin guidance at 02:49

```
tlab words work 02:38-02:55 --times --speakers
```

All four write "changed", three of them with a confidence below 0.6. The words around it are at 1.00.

```
tlab acoustics work 02:48.9-02:50.9
```

The level is 0 from 169.56 to 170.28 seconds, and at 170.30 the voice is back at once, with pitch.

```
tlab acoustics work 02:46.9-02:48.4; tlab acoustics work 02:42.2-02:44.2
```

Two ordinary pauses of the same speaker, both between sentences: 0.2 and 0.25 seconds at level 0. A pause on this recording always reads 0, so the 0 alone proves nothing, but the length stands out. A score is no help here: the manual says it does not count where there is a gap inside a word.

## Turns and voices

```
cp work/worksheet.md worksheet-before.md && tlab speakers work; diff worksheet-before.md work/worksheet.md && echo "worksheet unchanged"
```

23 turns by five voices, and two short stretches of another voice: the CFO inside the analyst's question at 04:01, and the analyst's "Understood." inside the CFO's turn at 04:11. The worksheet stayed the same.

```
tlab words work 03:55-04:14 --times --speakers
```

"Understood." has the analyst's voice with a lead of 11.3, so it opens his turn. In "And is that" the analyst leads by only 3.7, which means two people at once.

```
tlab acoustics work 03:59.6-04:04.4
```

After "fourth" there is a voiced sound of about 0.15 seconds at 182 Hz. The CFO's pitch in "fourth" is 172 Hz. The analyst's phone line gives no pitch in this question at all. So the CFO said something after "fourth".

```
tlab acoustics work 04:00.4-04:01.4 --step 0.01
```

The same in finer steps. The lead of her voice falls to 0 at 240.75 seconds, while the pitch goes on to 240.84. The second voice comes in on top of her last word.

```
tlab acoustics work 04:09.8-04:13.4
```

The silence of mark 14 lies between two speakers. The CFO's "contract" ends with its final "t", and the analyst starts 0.8 seconds later. Nothing is missing there.

```
tlab words work 05:16-05:48 01:00-01:06 01:30-01:42 --times --speakers --passes co2 | grep -v "^co2"
```

The platform has the CFO as the speaker at 01:01 and 05:25. The voice in both is Speaker 2, the CEO, with a lead of 9 to 16. The CFO starts at 01:38.

## The date, the dollars and a pitch check

```
tlab words work 06:00.5-06:05 03:21-03:26.5 00:27-00:29.5 01:15-01:22 --times
```

Two models write "the ninth of February, 2027" and two "9 February 2027". The house style wants dates as spoken, so it matters which was said.

```
tlab acoustics work 06:01.9-06:03.8
```

Between the long vowel of "nine" or "ninth" and "February" there is a gap without pitch and then one more short syllable at 363.30 seconds. "Nine February" has no such syllable, "ninth of February" does.

```
tlab acoustics work 03:22.6-03:24.6
```

Three separate syllables before "30 million", with a pause in front of the last. The analyst read out the letters U, S, D. His pitch in "worth" is 141 to 149 Hz, so the 182 Hz after "fourth" is not his.

```
tlab acoustics work 05:25.4-05:26.4 | awk 'NR%2==1'; tlab acoustics work 01:01.4-01:02.4 | awk 'NR%2==1'; tlab acoustics work 01:38.8-01:39.8 | awk 'NR%2==1'
```

The voice at 05:25 runs from 127 to 210 Hz and the voice at 01:01 from 126 to 195 Hz. The CFO at 01:38 runs from 183 to 268 Hz. The answer on Poland is the CEO's.

## Score what stays unclear

`jobs.json` holds two disputes: the end of the CFO's answer at 04:00, cut three ways as the manual asks for overlapping voices, and the date.

```
python3 -m json.tool jobs.json >/dev/null && echo ok; tlab words work 05:55-06:06 --times --passes co2
```

```
tlab acoustics work 06:04.5-06:05.4 | awk 'NR==1||NR%2==0'; tlab acoustics work 03:55.3-03:55.9 | awk 'NR==1||NR%2==0'
```

The jobs file is valid, and the clips start and end in a pause.

```
tlab score work jobs.json > score-1.txt 2>&1
```

It printed nothing for more than four minutes, while it waited for the computer to be free. The run itself took a minute or two. For the whole exchange three of the four free transcriptions write "fourth quarter". The `wv3` score puts "quarter" before a bare "fourth" in all three clips, by 5.6, 2.7 and 6.2. The `qw3` score has it the other way round, by 4.4, 27.4 and 1.6. The two scores cancel out. What decides is the CFO's pitch after "fourth", the free transcriptions, and a sentence that needs the word: "quarter" stays, with a line in the note. The date is clear: both scores and three of the four free transcriptions have "the ninth of February".

## Write the final text and look for hidden remarks

```
grep -c '^# ' work/final.txt; wc -w work/final.txt
```

`work/final.txt` was written from the worksheet: 23 turns.

```
tlab acoustics work 00:00-06:08 --step 0.05 > acoustics-all.txt; head -3 acoustics-all.txt; wc -l acoustics-all.txt; python3 - <<'EOF'
import re
rows=[]
for l in open('acoustics-all.txt'):
    m=re.match(r'\s*(\d+\.\d+)\s+(\d+)\s+(\d+)\s+(Speaker \d)\s+([+-]\d+\.\d+)',l)
    if m: rows.append((float(m[1]),int(m[2]),int(m[3]),m[4],float(m[5])))
turns=[("Speaker 1",1.2,24.7),("Speaker 2",25.7,97.6),("Speaker 3",98.8,172.9),("Speaker 1",173.8,182.2),("Speaker 4",183.4,206.2),("Speaker 2",207.4,216.3),("Speaker 4",216.6,217.1),("Speaker 2",217.6,234.1),("Speaker 3",235.0,240.7),("Speaker 4",240.8,243.2),("Speaker 3",244.0,250.8),("Speaker 4",251.6,260.7),("Speaker 3",261.7,272.0),("Speaker 4",272.9,274.8),("Speaker 1",275.8,282.0),("Speaker 5",282.9,293.1),("Speaker 3",293.9,304.0),("Speaker 5",304.2,304.6),("Speaker 3",305.0,315.2),("Speaker 5",316.1,324.6),("Speaker 2",325.5,346.8),("Speaker 5",347.8,350.0),("Speaker 1",351.0,367.4)]
def sp(t):
    for s,a,b in turns:
        if a<=t<=b: return s
    return None
print("loud frames with another leading voice, or outside every turn:")
run=None
for t,r,p,v,m in rows:
    s=sp(t)
    bad = r>150 and ((s and v!=s and m>1) or s is None)
    if bad:
        if run and t-run[1]<0.16: run[1]=t; run[2].append((r,v,m,p))
        else:
            if run: print(f"{run[0]:.2f}-{run[1]:.2f}", s0, run[2][:4])
            run=[t,t,[(r,v,m,p)]]; s0=s
if run: print(f"{run[0]:.2f}-{run[1]:.2f}", s0, run[2][:4])
EOF
```

A remark that no model wrote down would show up as sound led by another voice, or as sound between two turns. The only such place is the overlap at 04:00. The rest are the first and last hundredths of a second of known turns.

```
tlab words work 00:00-06:08 --times --passes co2 > words-co2.txt; python3 - <<'EOF'
import re
rows=[]
for l in open('acoustics-all.txt'):
    m=re.match(r'\s*(\d+\.\d+)\s+(\d+)\s+(\d+)\s+(Speaker \d)\s+([+-]\d+\.\d+)',l)
    if m: rows.append((float(m[1]),int(m[2]),int(m[3]),m[4]))
words=[(float(a),b) for a,b in re.findall(r'(\d+\.\d+):(\S+?)\(\d\.\d\d\)',open('words-co2.txt').read())]
runs=[];st=None
for i,(t,r,p,v) in enumerate(rows):
    if r==0:
        if st is None: st=t
    else:
        if st is not None:
            runs.append((st,t,[x[1] for x in rows[i:i+3]],rows[i][2])); st=None
for a,b,on,p in runs:
    d=b-a
    if d<0.15: continue
    prev=[w for tt,w in words if tt<a+0.05][-1:] ; nxt=[w for tt,w in words if tt>=b-0.12][:1]
    mark = "" if (prev and prev[0][-1] in ".?!") else ("comma" if prev and prev[0][-1]=="," else "INSIDE")
    print(f"{a:7.2f} {d:4.2f}s  {prev} -> {nxt}  onset {on} pitch {p} {mark}")
EOF
```

All silences of the call by length. The gap before "changed" is 0.75 seconds. The longest other pause in any of the CFO's turns is 0.3 seconds. With the length, the sudden start and the contradiction to the sentence before it, all three signs of a lost syllable are there. The text gets "unchanged", as on the fact sheet, and the place goes into the note.

## Check the platform and the text

```
tlab compare work --platform ../call/platform-transcript.docx
```

At least 65 of the platform's 858 words are wrong, 7.5%. Among them are the backlog (1.42 for 1.24), the organic growth (20% for 12%), the margin (14% for 15%), a lost "not" in "we do not see a risk", a sentence nobody said, two missing remarks ("Okay." and "Right.") and turns under the wrong name. Nothing in it was better than the models, apart from "quarter" at 04:00.

```
tlab verify work
```

One word that no model heard: "unchanged", see above. Seven left out: Olborg, Harbor and Sarah for the fact sheet's spellings, "14, sorry", "is that, sorry", "changed", and "dollars", which is now the $ sign. Four backed by one model: "Q1 27", which is notation, Aalborg and Sara from the fact sheet, and "quarter". Every line has its reason.

## Make the files

```
tlab docx work work/final.txt final.docx --title "Lumavik Q3 2026"; echo "---"; tlab srt work; echo "---"; tlab page work --title "Lumavik Q3 2026"; ls -la . work
```

A Word file with 23 turns and 842 words, 98 subtitles, and a web page of 2 MB with the text and the sound. 3 subtitles ask for more than 20 characters a second.

```
cat work/final.srt
```

No such file. The subtitles are called `subtitles.srt` and `subtitles.vtt`.

```
tlab text final.docx
```

All turns are there, with the right names and times.

```
cat work/subtitles.srt
```

Read from start to end. The text is complete and never mixes two speakers in one subtitle.

```
python3 - <<'EOF'
import re
t=open('work/subtitles.srt').read().strip().split('\n\n')
def s(x):
    h,m,r=x.split(':');sec,ms=r.split(',');return int(h)*3600+int(m)*60+int(sec)+int(ms)/1000
prev=0
for b in t:
    L=b.split('\n');a,z=[s(x) for x in L[1].split(' --> ')]
    txt=' '.join(L[2:]);n=len(txt.replace(' ','')) ;cps=len(txt)/(z-a)
    flag=[]
    if cps>20: flag.append(f'cps {cps:.1f}')
    if any(len(l)>42 for l in L[2:]): flag.append('long line')
    if len(L)>4: flag.append('3 lines')
    if z-a<0.8: flag.append(f'short {z-a:.2f}s')
    if a<prev-0.001: flag.append(f'overlap {prev-a:.2f}s')
    if len(L[2:])==1 and False: pass
    if flag: print(L[0],L[1],txt,flag)
    prev=z
print(len(t),'subtitles')
EOF
```

No long lines and no overlaps. Number 62, "and we expect to book it in the fourth quarter.", is on the screen for 1.45 seconds and asks for 32 characters a second, because the analyst starts on its last word. The other two are at 20 and 22.

```
unzip -l final.docx; unzip -p final.docx docProps/core.xml 2>/dev/null; echo; unzip -p final.docx docProps/app.xml 2>/dev/null; echo; grep -o '<title>[^<]*</title>' work/final.html; grep -o '<h1[^>]*>[^<]*' work/final.html | head -2
```

The Word file carries the title and no name of a person. The page has the right title.

```
python3 -c "
import json
for p in ['co2','pk3','wv3','qw3']:
    d=json.load(open(f'work/pass_{p}.json')); print(p,'|',d['model'],'|',d['lang'],'|',d['prompt'])"; rm acoustics-all.txt words-co2.txt score-1.txt worksheet-before.md; ls
```

The names the tool took from the fact sheet went to `wv3` and `qw3` only. All the names are among them, next to a few table heads such as "Name", "Role" and "Key". The four scratch files were removed. The scores are in `work/scores_jobs.json`.

```
tlab acoustics work 02:50.26-02:50.42 --step 0.005; tlab words work 05:22.4-05:24 --times --passes co2; tlab acoustics work 05:23.0-05:23.4 --step 0.01
```

One last look at 02:49, to compare it with a whole "ch". In "changes" at 05:23 the "ch" is 0.08 seconds of noise without pitch before the vowel. Before "changed" there is none: the level goes from 3 to 1501 within 0.005 seconds, already on the vowel. The start of the word is cut off, so "unchanged" stands.
