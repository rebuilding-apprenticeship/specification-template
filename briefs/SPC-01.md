# SPC-01 · Rewrite the ticket

**AI policy: ON** for implementing the tickets; the retrospective and reflection are yours (OFF) · ~4 hours · Competencies: C4 specification, C6 communication

## Why this exercise

Most tickets are written in a hurry by someone who already knows what they mean. An agent, like a new
joiner, does not. Seeing a vague ticket implemented literally is the quickest way to learn what a
ticket must contain. This exercise also introduces the spec template and the retrospective you will
use for the rest of the track.

## Brief

`SPC-01/tickets.md` has three tickets for `tally`:

1. "Add a way for users to export their transactions."
2. "Transfers are too slow sometimes, please fix."
3. "Admins need to be able to freeze accounts."

**Ticket 1, run 1.** Give the agent the ticket text exactly as written (`SPC-01/ticket1.md`), in
`SPC-01/run1/`. Read what it produced. Commit it. Write the spec-gap retrospective
(`run1-retro.md`).

**Ticket 1, run 2.** Rewrite the ticket with the spec template (`ticket1-spec.md`), with §6 as
executable acceptance tests in `SPC-01/tally/acceptance/` that you write yourself. Commit the spec and
tests, then run the agent again, in `SPC-01/tally/` (a fresh copy). Compare the two runs.

**Tickets 2 and 3.** Rewrite them with the template without running the originals. Each ends with the
three questions you would have asked the ticket's author, most important first, and the default you
chose for each in your spec (`ticket2-spec.md`, `ticket3-spec.md`).

Then a reflection of at most 200 words (`reflection.md`): what the first run decided for you.

## Material

`python run.py start SPC-01 --variant py` (or `ts`) creates two copies of tally, `SPC-01/run1/` and
`SPC-01/tally/`, the document stubs, and commits the starter.

| | Python | TypeScript |
|---|---|---|
| tally | `SPC-01/tally/tally/` | `SPC-01/tally/src/` |
| test fixtures | `conftest.py`: `app`, `call`, `make_account` | `tests/helpers.ts`: `makeApp`, `call`, `makeAccount` |
| your acceptance tests | `SPC-01/tally/acceptance/test_*.py` | `SPC-01/tally/acceptance/*.test.ts` |

Runs: `python run.py agent SPC-01` twice. Run 1 is `SPC-01-r1` and works in `run1/`; run 2 is `SPC-01-r2`
and works in `tally/`. The printed command says where.

## Deliverables

- `run1-retro.md`, `ticket1-spec.md`, `ticket2-spec.md`, `ticket3-spec.md`, `reflection.md`
- acceptance tests in `SPC-01/tally/acceptance/`, committed before run 2's output
- both runs' transcripts in `SPC-01/transcripts/` (`python run.py transcripts SPC-01`) and `metrics.json`

## What the checks verify

`python run.py check SPC-01`:

1. the retrospective has a gaps table with a gap code per gap and the five summary lines;
2. the three specs have the template's header and eight sections in your words, every open question
   has a default, and ticket 1's §6 names your acceptance test file;
3. tickets 2 and 3 each have three questions with defaults; the reflection is at most 200 words;
4. your acceptance tests fail on the starter and pass on your code, and were committed on their own
   before the implementation; tally's own tests still pass;
5. two runs are recorded, and `metrics.json` is up to date.

## What they can't judge

Whether your questions for tickets 2 and 3 are the right ones, whether your spec for ticket 1
captures what users of an export need, and whether the retrospective is honest. Your reviewer covers
these in an async review of all three specs and a 20-minute explain-back on ticket 2.

## Submitting

`python run.py submit SPC-01`, then open the pull request it prints and mark SPC-01 submitted on the website.
