# SPC-02 · First spec, first diff against intent

**AI policy: ON** for implementation; the intent note, annotations and retrospective are yours (OFF) · ~5 hours · Competencies: C4, C2 reading, C3 verification

## Why this exercise

The point of writing a spec is to get what you intended. To check that, you have to read the agent's
output against your intent, not just against your spec, and notice where they differ. This is a
reading exercise as much as a writing one.

## Brief

Feature: **spending limits**. An account owner can set a daily spending limit on an account.
Transfers that would take the day's outgoing total above the limit are rejected.

1. Before writing the spec, write a half-page **intent note** in your own words (`intent-note.md`):
   what you want to be true, including how "day" should work, what counts as "spending", and what
   happens to refunds. **Commit it before the spec.** The agent never sees it.
2. Write `spec-v1.md`, with acceptance tests in `SPC-02/tally/acceptance/`. Commit, then run the
   agent once (`python run.py agent SPC-02`). Commit its output.
3. Read the diff (`git diff HEAD~1 -- SPC-02/tally`) against your intent note, not your spec. In
   `diff-annotations.md`, mark every place where the code does something the note did not want, or
   fails to do something it did. Classify each: **spec-wrong**, **spec-silent** or **agent-ignored**.
4. Write the retrospective (`retro-run1.md`), revise the spec as `spec-v2.md` (and your tests, in a
   commit of their own), and run the agent once more.

## Deliverables

- `intent-note.md` (committed before `spec-v1.md`), `spec-v1.md`, `spec-v2.md`, `diff-annotations.md`, `retro-run1.md`
- acceptance tests in `SPC-02/tally/acceptance/`; two runs' transcripts; `metrics.json`

## What the checks verify

1. the intent note's four sections are filled in, and it was committed before the spec;
2. both specs follow the template; v2's §6 names your test file;
3. at least three annotations, each with a location, what the code does, what you intended and a classification;
4. the retrospective's structure and gap codes;
5. your acceptance tests fail on the starter, pass now, were committed before the implementation; tally's own tests still pass;
6. two runs recorded; `metrics.json` up to date.

## What they can't judge

Whether your annotations are right (a spec-silent gap you called agent-ignored), whether the
intent note was really written first in spirit, and whether the concurrency of limit enforcement is
handled. Your reviewer covers these in an async review and a 25-minute explain-back.

## Submitting

`python run.py submit SPC-02`.
