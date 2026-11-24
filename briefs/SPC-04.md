# SPC-04 · Acceptance criteria first, as tests

**AI policy: ON** for implementation; **acceptance tests OFF** · ~6 hours · Competencies: C4, C3

## Why no tools for the tests

The most precise way to say how success will be recognised is to write the tests before the
implementation exists. Executable acceptance criteria remove most ambiguity, and they are hard for an
agent to satisfy dishonestly if they are good. If they are bad (vacuous, over-mocked, too narrow), an
agent will satisfy them while missing the point, and you will see that happen. The acceptance tests
are your statement of intent. If an agent writes them, it has written the spec.

Nobody checks whether you used AI for the tests. If you do, you lose the exercise.

## Brief

Feature: **recurring transfers** (weekly or monthly, with an end date or a count).

1. Write the spec, with §6 Acceptance criteria as executable tests in `SPC-04/tally/acceptance/`.
   Write the tests yourself. They must fail now, because the feature doesn't exist. Commit them on
   their own.
2. Run the agent with the spec and the test files as context (`python run.py agent SPC-04`). Tell it that it
   **must not modify** anything in `acceptance/`. The checks read the history: a commit after the
   implementation started that changes your acceptance tests fails a check.
3. When your tests pass, read the implementation against your intent. Where does it do something you
   didn't mean? Did your tests let it?
4. Retrospective (`retro.md`) with one extra column: **"Did my test let a wrong implementation pass?"**

## Material

Time comes only from `app.clock`; the fixture's clock is a `FixedClock` you move with
`app.clock.advance(days=1)` (`(app.clock).advance({days: 1})` in TypeScript). Background work goes
through `worker.run_once(app, now)`, which production calls every 10 seconds and which may run twice
for the same instant after a crash.

## Deliverables

`spec.md`, `retro.md`, acceptance tests, transcripts, `metrics.json`.

## What the checks verify

1. spec structure, §6 naming your test file; retrospective with the extra column filled in;
2. acceptance tests fail on the starter, pass now, were committed on their own before the
   implementation, and did not change after the implementation started;
3. tally's own tests still pass; at least one run recorded; `metrics.json` up to date.

## What they can't judge

Whether your tests encode the behaviour that matters (month ends, time zones, inclusive end dates,
retries, cancelling mid-series), whether they are coupled to an implementation that doesn't exist yet,
and whether they would catch a wrong implementation. After you submit, your reviewer runs a set of
probes of the intended behaviour against your implementation and discusses what they found in a
25-minute explain-back.

## Submitting

`python run.py submit SPC-04`.
