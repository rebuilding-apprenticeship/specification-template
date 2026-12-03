# SPC-05 · Decompose for several agent runs

**AI policy: ON** · ~8 hours · Competencies: C4, C1, C6

## Why this exercise

Larger changes don't fit in one spec. Decomposition is a design skill: deciding the order of work, the
seams between parts, and what each part must guarantee to the next. A bad decomposition produces
parts that each pass their own criteria and don't fit together.

## Brief

Feature: **cross-currency transfers**. A transfer between accounts in different currencies converts
at a rate from the rates service, and the rate an owner is shown is locked for 30 seconds.
Statements (transactions) show both currencies.

This is too large for one run. Produce:

1. A **decomposition plan** (`plan.md`): 3 to 6 parts, the order, the interface each provides to the
   next, what can run in parallel, a dependency diagram, and the rules several parts share (rounding,
   the rate lock), stated once.
2. A full spec for each part (`parts/part-1.md`, `parts/part-2.md`, …).
3. For each part, in order: commit its acceptance tests (named after the part,
   `acceptance/test_part2_….py` or `acceptance/part2-….test.ts`), run the agent on its own branch,
   merge. Record each merge in `merge-log.md`.

After the last merge, all your acceptance tests must pass together. In your retrospective, add a
**Seams** section: where parts didn't fit, and whether the plan or a sub-spec was at fault.

## Material

`app.rates` is a stub of the rates service: `app.rates.get("USD", "EUR")` returns
`{base, quote, rate, as_of}`, with `rate` a six-place decimal string in major units. Make it fail with
`app.rates.fail = True` (`app.rates.fail = true`), or slow with `StubRates(latency_ms=…)`. Each
currency's minor units are in `money.py` / `money.ts`.

## Deliverables

`plan.md`, `parts/part-N.md` per part, `merge-log.md`, `retro.md` with Seams, acceptance tests per
part, at least one run per part, `metrics.json`.

## What the checks verify

1. the plan lists 3 to 6 parts with what each delivers and its interface, and the order, diagram and shared rules sections;
2. a spec per part following the template; acceptance test files for every part;
3. all acceptance tests fail on the starter and pass after the last merge; each part's tests were
   committed on their own before an implementation commit;
4. tally's own tests still pass; a merge-log row per part; retrospective with gap codes and Seams;
5. at least one run per part (three minimum); `metrics.json` up to date (total runs and cost are in it).

## What they can't judge

Whether the parts are split by capability or by layer, whether the shared rules really are stated
once, and what happens when the rates service is down if no part says. Your reviewer covers these in
an async review and a 30-minute explain-back.

## Submitting

`python run.py submit SPC-05`.
