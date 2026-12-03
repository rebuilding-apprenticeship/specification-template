# SPC-09 · Reviewing someone else's spec

**AI policy: ON** (the agent implements the spec under review, to test your predictions) · ~4 hours · Competencies: C4, C2, C6

## Why this exercise

Seniors spend much of their time reviewing other people's plans. Reviewing a spec is cheaper than
reviewing the code that comes from a bad one. Reviewing also shows you your own habits from the outside.

## Brief

You review two specs: `SPC-09/seeded-spec.md`, written for this exercise with known problems, and
`SPC-09/peer-spec.md`, another learner's spec that your reviewer adds (anonymised, with consent).
For each, in `review-seeded.md` and `review-peer.md`:

1. Review it with the checklist. Write comments as you would on a real document: located (a section,
   such as §4, or a quoted phrase), specific, with a suggested change.
2. Predict three things an agent will get wrong from this spec. Write them down **before** the run.
3. Run the agent on the seeded spec in `SPC-09/tally/` (`python run.py agent SPC-09`), and on the peer spec
   too if it fits tally. Fill in what happened against each prediction.
4. Write a short summary for each author: the two most important changes.

The checklist: Could someone build a client against §5 before any code exists? Does every
acceptance criterion have a way to fail? Is there a criterion for each unhappy path? Does every
constraint have a number or a yes/no test? Is every non-goal something a reasonable implementer might
do? Is anything stated twice in different words? Would a new team member understand §2? Does every
open question have a default?

## Deliverables

`review-seeded.md`, `review-peer.md`, the run transcripts, `metrics.json`.

## What the checks verify

1. each review has a comments table (location, problem, suggested change: at least five for the
   seeded spec, three for the peer's), three predictions with outcomes, and a summary for the author;
2. your comments on the seeded spec locate at least three of its planted problems (a comment counts
   when its location names the right section and it says what is wrong; the check reports how many,
   not which);
3. a run recorded; `metrics.json` up to date.

## What they can't judge

Whether your comments are useful and kind, whether you rewrote the spec instead of reviewing it, and
why a prediction failed. Your reviewer reviews your review; the peer author rates your comments.
Marking SPC-09 submitted reveals the list of planted problems.

## Submitting

`python run.py submit SPC-09`.
