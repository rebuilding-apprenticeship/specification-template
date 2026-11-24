# SPC-12 ★ · Gate: design note and spec for your service

**AI policy: ON** for implementation; the design note, spec and retrospective are your own writing (the agent may be used for research and prototypes, transcripts included) · ~12 hours over two weeks + 30-minute explain-back · Competencies: C4, C6, C3, C1

## Why this exercise

The gate joins this track to the next. You specify a real feature in the service you will own for
the rest of the programme, have the agent build it, and live with the result. The feature matters
because you will operate it.

## Brief

Choose a feature for your service with your mentor. It should take a competent engineer two to four
days, and touch at least two of: storage schema, external interface, background processing, or an
external dependency.

1. **Design note** (`design-note.md`, at most three pages): problem, constraints, at least two
   options, recommendation, what would change your mind.
2. **Spec** (`spec.md`) with the full template. Every §4 constraint ends with `Check: …`. §6 is
   executable acceptance tests you write yourself, in your service's repository; §7 is a
   verification plan including rollout and what to watch after deploy.
3. **Implementation** by the agent, in your service's repository. You may decompose, SPC-05 style.
   Your run budget is **8 runs**: going over is allowed, recorded and discussed.
4. **Verification** (`verification-report.md`): carry out your §7 plan, including at least one
   breaking case of your own design.
5. **Spec-gap retrospective** (`retro.md`) covering all runs.
6. **Deploy** the feature to your operations environment and observe it for at least 48 hours
   (`observation.md`).

## Your service's repository

The checks don't know your service. Tell them where it is in `SPC-12/gate.toml`: the repository path,
the commit before the feature (`base`), where the acceptance tests and the implementation live, and
the command that runs your acceptance tests (exit code 0 means pass). Commit, in your service's
repository, the acceptance tests on their own, then each run's output.

`python run.py agent SPC-12` reads `gate.toml` and prints the command to launch the agent in your service's
repository. Transcripts and metrics stay in this repository.

## Deliverables

All six documents and `gate.toml` in `SPC-12/`, the runs' transcripts, `metrics.json`; in your
service's repository, the acceptance tests and the feature.

## What the checks verify

1. `gate.toml` points at a git repository and a base commit that exist;
2. the design note has at least two options with all four fields; the spec follows the template and
   every constraint has a check;
3. your test command fails at `base` (with today's acceptance tests) and passes now; the tests were
   committed on their own before an implementation commit;
4. the verification report has its table and a breaking case; retrospective and observation notes structure;
5. runs recorded; `metrics.json` up to date with runs used against the budget of 8.

## What they can't judge

Almost everything the gate is about: whether the spec anticipates what a senior would probe, whether
constraints are met, how the feature behaves in its first 48 hours. Your mentor writes five to ten
hidden probes after reading the spec and runs them against the deployed feature. Your mentor and a
second senior review independently, then hold a 30-minute explain-back with you.

## Submitting

`python run.py submit SPC-12`.
