# SPC-07 · Design note with trade-offs

**AI policy: ON** for research and prototypes; **the note itself is your own writing** · ~8 hours · Competencies: C4, C6, C1

## Why this exercise

Before a spec there is often a decision: which of several reasonable approaches to take. A design
note makes the decision visible, states the options fairly, and says what would change the choice.
Agents are useful here for quick prototypes that test an assumption, but the weighing is yours.

## Brief

`dispatch` needs to notify drivers of new jobs **within 5 seconds**. Today the driver app polls every
30 seconds (`notify.py` / `notify.ts` only appends to an outbox). Options include polling faster,
server-sent events, WebSockets, and push notifications through a third-party provider.

Write `design-note.md` (at most three pages, about 1,500 words): problem and constraints; at least
three options, each with how it works, its costs, its failure modes and its operational burden; a
recommendation; and what evidence would change it. Use the agent to build **one or two** throwaway
prototypes in `SPC-07/prototypes/p1/` (and `p2/`), each testing one specific assumption in your note
(for example "SSE through our load balancer drops idle connections at 60 s"). Each prototype has a
`README.md` that says it is **throwaway**, which assumption it tests, and the result. Report each
result in the note.

Then write the spec for the recommended option (`spec.md`).

## Material

- `SPC-07/tools/lb_sim.py`: a TCP proxy that behaves like the production load balancer (60 s idle
  timeout, a connection cap). `uv run --project course/checks python SPC-07/tools/lb_sim.py --help`.
- `SPC-07/tools/push_stub.py`: the push provider, with configurable latency, failures and rate limit.
- `SPC-07/dispatch/`: a copy of dispatch for prototypes that need it.

## Deliverables

`design-note.md`, `prototypes/p1/` (and `p2/`), `spec.md`, prototype runs' transcripts, `metrics.json`.

## What the checks verify

1. the note has a summary, problem, constraints, at least three named options with all four fields,
   a recommendation, what would change your mind, prototypes and open questions; at most 1,500 words;
2. one or two prototype folders, each with a README marked throwaway, each mentioned in the note;
3. the spec follows the template; prototype runs recorded; `metrics.json` up to date.

## What they can't judge

Anything about the quality of the decision: whether the options are compared fairly, whether the
prototype tested the riskiest assumption, whether the recommendation follows. A peer reviews the note
first, then your reviewer plays a sceptical tech lead in a 30-minute explain-back.

## Submitting

`python run.py submit SPC-07`.
