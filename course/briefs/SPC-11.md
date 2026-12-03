# SPC-11 · Measuring your own specs

**AI policy: OFF** · ~3 hours · Competencies: C4, C6

## Why no tools here

This is reflective writing over your own data. By now you have written about a dozen specs and
retrospectives, and the numbers from each are in its `metrics.json`. Looking at that data honestly and
drawing conclusions is how a set of exercises becomes a habit. It is also practice in reading metrics
critically: which numbers mean something, and which don't. An agent can summarise numbers; it can't
tell you which of your habits produced them.

Nobody checks whether you used AI. If you do, the only person who loses is you.

## Brief

Run `python run.py spec-dashboard`. It recomputes every exercise's metrics and writes `SPC-11/dashboard.md`:
runs, runs to green, model requests, prompts, cost, spec revisions, whether your acceptance tests pass,
and the gap codes from your retrospectives, with a total gap profile.

Write a two-page analysis (`analysis.md`):

1. Your three most frequent gap types, with an example of each from your own work.
2. Which metric best reflects how good your specs actually were, and which is misleading. Give examples.
3. One case where the metrics say a spec was good but you think it wasn't, or the reverse.
4. What you will do differently.

And a personal spec checklist of at most seven items (`checklist.md`): what you, specifically, need
to check before calling a spec ready. You will use it in SPC-12 and in the ownership track.

## What the checks verify

1. `dashboard.md` exists; the four analysis sections have at least 40 words each, and section 1 names three gap codes;
2. the checklist has three to seven items, none a near copy of the track checklist.

## What they can't judge

Honesty and insight, which is the whole exercise. Your reviewer covers it in a 20-minute mentoring
conversation.

## Submitting

`python run.py submit SPC-11`.
