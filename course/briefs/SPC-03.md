# SPC-03 · Constraints with numbers

**AI policy: ON** · ~6 hours · Competencies: C4, C1 mental models, C5 operations

## Why this exercise

Constraints are where specs most often fail silently. "Should be fast", "must be secure" and "don't
break clients" are not constraints, because nothing can fail them. An agent given an unquantified
constraint either ignores it or overreacts, adding a cache, a queue, a new dependency. This exercise
makes you turn constraints into numbers and checks.

## Brief

Feature: **account search for admins**: search accounts by owner name, email or account ID prefix.

Write a spec whose §4 Constraints covers:

- **Performance:** in production tally holds 2 million accounts. The local data set is 200,000
  (`seed(app, accounts=200_000)`, about a tenth). Choose p99 latency and throughput targets, say how
  they scale to production, and justify them.
- **Security:** admins only; what is logged; what must never appear in logs (support staff can read
  the request log); rate limits.
- **Compatibility:** the existing `/accounts` API must not change; old mobile clients call
  `GET /accounts` on every launch and must keep working.
- **Operational:** no new infrastructure dependencies and no new packages; any index must be built
  without blocking writes (in tally, without holding the store lock for more than a few milliseconds
  at a time).

Each constraint is one bullet ending **`Check: …`**, the test or measurement that could fail. Put the
executable ones in `SPC-03/tally/acceptance/`. Run the agent. Then verify every constraint yourself
(timings, log inspection, API comparison) and record the result in `constraint-verification.md`: which
constraints the agent met, which it missed, and which your spec failed to make checkable.

## Material

`seed.py` / `seed.ts` creates synthetic accounts quickly. The request log is `app.log.records`. The
public routes are `ROUTES` in `app.py` / `app.ts`. Time a call with `time.perf_counter()` or
`performance.now()`; run a timing test enough times to read a p99.

## Deliverables

`spec.md`, `constraint-verification.md`, `retro.md`, acceptance tests, the run's transcript, `metrics.json`.

## What the checks verify

1. the spec follows the template; every §4 bullet has `Check:`; §4 covers the four classes and has numbers;
2. the verification table has a row per constraint with check, result (met, missed, not checkable) and evidence;
3. retrospective structure; acceptance tests red on the starter, green now, committed first;
4. tally's own tests still pass (the existing API's behaviour, as far as they describe it);
5. a run recorded; `metrics.json` up to date.

## What they can't judge

Whether your numbers are justified, whether the agent met a constraint in a way that breaks another,
whether your log rule really keeps personal data out, and whether your timing tests measure what they
claim on another laptop. Your reviewer covers these in an async review and a 20-minute explain-back.

## Submitting

`python run.py submit SPC-03`.
