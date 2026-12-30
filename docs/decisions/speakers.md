# The tool finds the speakers, and you name them

## Context

A transcript needs the right name on every turn. Until version 1.3 you had to mark a stretch of the recording for every speaker, and the tool learnt the voices from those. That took a careful first listen, and a speaker left out was given to someone else.

## Decision

`tlab asr` finds the voices by itself, with a diarisation model on pieces of four minutes and a comparison of voices that links the pieces. It calls them "Speaker 1" and so on, and you give the names. Marking stretches by hand stays possible with `tlab speakers --speaker`, for voices the tool confuses.

The model runs on pieces, not on the whole call, because it knows eight voices at most and numbers them anew each time. The comparison never joins two voices of one piece.

## Consequence

A draft has its speakers without any work, and [the measurements](../choosing-the-models.md#who-speaks) say how often they are right. The number of speakers is now an estimate: two voices that sound alike can become one, and you have to notice. Voice prints are made for a moment and not saved, because they would tell who somebody is.
