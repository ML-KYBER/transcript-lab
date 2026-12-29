# Voice models from seed stretches

## Context

A transcript needs real names on turns. The operator of a job can usually point to a stretch where each person certainly speaks.

## Decision

Train one Gaussian mixture per named speaker on those stretches and label every word, instead of clustering voices automatically.

## Consequence

The labels carry names from the start and the number of speakers is never guessed. The operator has to find the stretches, and a speaker left out is given to someone else.
