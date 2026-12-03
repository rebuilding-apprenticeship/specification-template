# SPC-10 · Same spec, three runs

**AI policy: ON** · ~6 hours · Competencies: C4, C3, C2

## Why this exercise

One successful run proves little. Agents vary between runs and between models. A spec is robust if it
produces correct implementations consistently. Comparing several implementations of the same spec is
also the fastest way to find where the spec left room: wherever the runs disagree, the spec was silent.

## Brief

Take your final spec from SPC-04 (recurring transfers, `TARGET=tally`) or SPC-06 (driver hours,
`TARGET=dispatch`). `python run.py start SPC-10 --variant py --target tally` copies your acceptance tests from
that exercise into `SPC-10/acceptance/`. Put the spec in `SPC-10/spec.md`.

1. Round 1: run it three times (`python run.py agent SPC-10`, three times: runs 1 to 3), and once with a
   different model (`python run.py agent SPC-10 --model <another model>`: run 4). Each run gets a fresh copy of
   the starter in `SPC-10/runs/rN/`. Commit each run's output on its own.
2. `python run.py spec-diff` runs your acceptance tests against every run.
3. Compare the four implementations. List every behavioural difference in `differences.md`, each
   confirmed by a test you name. For each: does the spec permit both? Is that acceptable? If not, it's a gap.
4. Revise the spec (`spec-v2.md`) to remove unacceptable variation, and run three more times
   (runs 5 to 7). Write up round 2.
5. A reflection of at most 200 words: what a robust spec looks like.

## Deliverables

`spec.md`, `spec-v2.md`, `differences.md`, `reflection.md`, `SPC-10/acceptance/`, `runs/r1` to `r7`
with seven transcripts, `metrics.json` (which records every run's acceptance result).

## What the checks verify

1. four round-1 runs exist, with transcripts, and run 4 used a different model from the others;
2. your acceptance tests fail on the starter;
3. the differences table has at least two complete rows; round 2 is written up; `spec-v2.md` follows the template;
4. seven runs recorded; the reflection is at most 200 words; `metrics.json` up to date.

The checks don't require every run to pass your tests: how many do, before and after the revision, is
the result.

## What they can't judge

Whether you over-constrained the spec to remove all variation, whether the differences you accepted
are acceptable, and why each run diverged. Your reviewer covers these in a 20-minute explain-back.

## Submitting

`python run.py submit SPC-10`.
