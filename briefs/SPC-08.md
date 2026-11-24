# SPC-08 · Specifying under ambiguity

**AI policy: ON** for implementation; questions and retrospective are yours · ~5 hours · Competencies: C4, C6

## Why this exercise

Requirements are rarely complete, and the stakeholder doesn't always know what they want. The skill
is to ask the few questions whose answers most change the work, state defaults for the rest, and keep
moving. An agent faced with ambiguity guesses silently. A good engineer makes the guess visible.

## Brief

A stakeholder (your reviewer, in a 20-minute live session) wants **"a loyalty scheme where customers
get cashback on transfers"**. You may ask **at most six questions**. The stakeholder answers honestly
but only what was asked, and some answers will be "I don't know, what do you suggest?"

1. Before the session, write your questions and rank them (`questions.md`). **Commit it.**
2. Write up the session (`stakeholder-chat.md`).
3. Write `spec-v1.md`. §8 Open questions lists what is still unknown and the default you chose for
   each. Write acceptance tests, commit, run the agent, commit its output.
4. The stakeholder then gives you one piece of information they "forgot". Add it to the chat
   write-up, revise the spec as `spec-v2.md` (and the tests, in their own commit), and run again.
5. Retrospective with an extra column: **"Was this a question I should have asked?"**

## Deliverables

`questions.md` (committed before `spec-v1.md`), `stakeholder-chat.md`, `spec-v1.md`, `spec-v2.md`,
`retro.md`, acceptance tests, two runs' transcripts, `metrics.json`.

## What the checks verify

1. at most six ranked questions, each with why it matters, committed before the spec;
2. the session and the late fact are written up; both specs follow the template, with defaults for every open question;
3. retrospective with the extra column; acceptance tests red on the starter, green now, committed first;
4. tally's own tests still pass; two runs recorded; `metrics.json` up to date (spec revisions are in it).

## What they can't judge

Whether your questions were the ones that mattered, what you could have decided yourself, and how
much of the spec the late fact changed. The live session itself is part of the review, plus a
20-minute explain-back.

## Submitting

`python run.py submit SPC-08`.
