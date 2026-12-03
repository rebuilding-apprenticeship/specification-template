# SPC-06 · Specifying a change to legacy code

**AI policy: ON** (the agent may help with characterisation tests; you review each one) · ~8 hours · Competencies: C4, C2, C3

## Why this exercise

Most real changes are to code nobody fully understands. A spec for a legacy change must say what must
**not** change as clearly as what must, and that requires reading the code first. Agents are keen to
"improve" legacy code they touch, and an unbounded legacy change is how outages start.

## Brief

`dispatch` assigns delivery jobs to drivers. Operations want a new rule: **drivers who have worked
more than 10 hours in the last 24 must not be assigned new jobs.**

1. Read the assignment code (`dispatch/assign.py` or `src/assign.ts`, and what it calls) and the
   production log sample (`course/targets/dispatch/logs/assignments-sample.log`). Write a one-page
   **current behaviour note** (`behaviour-note.md`): how assignment works today, and the behaviours
   you believe callers depend on, each with where you saw it.
2. Write **characterisation tests** for those behaviours in `SPC-06/dispatch/characterisation/`, so
   that any change to them shows up. They must pass on the code as it is. You may use the agent to
   help, but review each test.
3. Write the spec (`spec.md`). §3 Non-goals and §4 Constraints must be specific about what must not
   change. Write the new rule's acceptance tests in `SPC-06/dispatch/acceptance/`. Commit.
4. Run the agent. Check that the characterisation tests still pass and the new rule works.
5. Retrospective, and a short note on what you would refactor later and why not now (`refactor-later.md`).

## Material

| | Python | TypeScript |
|---|---|---|
| dispatch | `SPC-06/dispatch/dispatch/` | `SPC-06/dispatch/src/` |
| fixtures | `conftest.py`: `at`, `add_driver`, `add_shift`, `add_job`, `add_cancellation`, `complete_job` (the db resets per test) | `tests/helpers.ts`: same names in camelCase, `resetDb()` in `beforeEach` |
| your tests | `characterisation/test_*.py`, `acceptance/test_*.py` | `characterisation/*.test.ts`, `acceptance/*.test.ts` |

`python run.py test SPC-06` runs dispatch's tests, your characterisation tests and your acceptance tests.

## Deliverables

`behaviour-note.md`, characterisation tests, `spec.md`, acceptance tests, `retro.md`,
`refactor-later.md`, the run's transcript, `metrics.json`.

## What the checks verify

1. the behaviour note's sections are filled in and name the characterisation tests;
2. characterisation tests pass on the starter and still pass on your code;
3. new-rule acceptance tests fail on the starter and pass now, committed before the implementation;
4. dispatch's own tests still pass; spec, retrospective and refactor note structure;
5. a run recorded; `metrics.json` up to date, including the lines the change touched in each file.

## What they can't judge

Whether your note found the behaviours callers really depend on, whether your characterisation tests
assert what the code does rather than what you think it should, and whether the agent's change is
minimal. Your reviewer runs a hidden set of "must not change" probes after you submit, and covers the
rest in a 30-minute explain-back.

## Submitting

`python run.py submit SPC-06`.
