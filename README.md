# Specification (SPC)

Weeks 9–18. Directing an agent well is mostly stating clearly what is wanted, what constraints apply
and how success will be recognised. It is the same skill as writing a good design note or a good
ticket. In this track you write specs, hand them to an agent, read what comes back against what you
meant, and write down what you left unsaid. That last step, the **spec-gap retrospective**, is where
the learning is.

Two codebases, both small enough to read in an evening, both in Python and TypeScript with the same
behaviour:

- **`tally`** (`course/targets/tally/`): the wallet and ledger from the verification track, in memory.
  Most exercises add a feature to it. Read `course/targets/tally/README.md` before SPC-01.
- **`dispatch`** (`course/targets/dispatch/`): an older delivery-scheduling service that nobody has
  touched in years. SPC-06 and SPC-07.

The gate, SPC-12, is a feature in **your own service** from the ownership track.

This is one repository for the whole track. Each exercise is a branch that you open as a pull
request for review. `python run.py start` copies the codebase into the exercise's folder (`SPC-04/tally/`),
and that copy is what you and the agent change.

## Setup (once)

**Use a codespace.** On your repository's GitHub page choose **Code → Codespaces → Create codespace on main**. It opens VS Code in your browser with Python, Node 22, Go (to build resillm), uv, Claude Code and the checks' tools installed. It works the same on any laptop. When it's ready, install resillm (next section) and run `python run.py doctor`.

**Or work on your own machine** (macOS, Linux or Windows):

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), Python 3.11+, and Go 1.22+ (for resillm). For the TypeScript variant, Node 22 or newer; the code runs `.ts` files directly.
   - **macOS:** `brew install uv python go node`
   - **Windows:** `choco install uv python golang nodejs` (in an administrator PowerShell)
2. Install **resillm** and **Claude Code** (see the next section), and have your own Anthropic API key.
3. Run `python run.py setup`, then `python run.py doctor`. Add `python run.py hooks` if you want the exercise's checks before each commit.

On macOS, if `python` isn't found, use `python3`.

## Agent access: resillm

You use your own key, through **resillm**, an open-source proxy
([github.com/maneeshchaturvedi/resillm](https://github.com/maneeshchaturvedi/resillm), MIT). resillm holds the key, caps what you can spend, and records every request and response of a
session to `transcripts/<session>.jsonl`. Those transcripts go into your submission, and your
reviewer reads them.

Install it once (needs Go 1.22+):

```
git clone https://github.com/maneeshchaturvedi/resillm ~/src/resillm
cd ~/src/resillm && go install ./cmd/resillm      # into $(go env GOPATH)/bin; or set RESILLM=/path/to/resillm
```

Then, for each agent run:

```
export ANTHROPIC_API_KEY=sk-ant-…        # your key, in this shell only (PowerShell: $env:ANTHROPIC_API_KEY = "sk-ant-…")
python run.py agent SPC-04                     # starts resillm on 127.0.0.1:8787 if needed, names the run SPC-04-r1,
                                         # and prints the exact command to launch Claude Code against it
# … in a new terminal, run the printed command, give the agent your spec, let it work …
git commit …                             # commit the agent's output on its own: "SPC-04: run 1 output"
python run.py transcripts SPC-04               # exports SPC-04-r1 as .md and .jsonl into SPC-04/transcripts/
python run.py spec-metrics SPC-04              # requests, prompts, tokens, cost, tests first?, runs to green
```

What `python run.py agent` does: writes `.resillm/config.yaml` (ignored by git; `.resillm/config.example.yaml`
shows it) with your key as `${ANTHROPIC_API_KEY}`, so the key itself is never written to disk; a
spending cap (default $4 an hour and $10 a day; set the `BUDGET_HOUR` and `BUDGET_DAY` environment variables to change it); transcripts into
`transcripts/`. It starts resillm if nothing answers on the port, and prints a command like:

```
cd SPC-04/tally
env -u ANTHROPIC_API_KEY ANTHROPIC_BASE_URL=http://127.0.0.1:8787 ANTHROPIC_AUTH_TOKEN=resillm-placeholder \
  ANTHROPIC_CUSTOM_HEADERS="X-Resillm-Session: SPC-04-r1" claude
```

`ANTHROPIC_AUTH_TOKEN` is a placeholder: resillm drops it and sends your key upstream. The header
picks the transcript file. Each `python run.py agent` is a new run (`-r2`, `-r3`, …); `--run 1` goes back to an
earlier one. `--model …` passes a model to the agent (SPC-10). On Windows the printed command is for PowerShell. `python run.py agent-stop` stops resillm.

**Other agents.** Any agent that speaks the OpenAI chat API works too: base URL
`http://127.0.0.1:8787/v1`, any placeholder key, model `default`, and the header
`X-Resillm-Session: SPC-04-r1` if the tool can send custom headers. If it can't, the run lands in
`transcripts/unsorted.jsonl`; rename it to `SPC-04-r1.jsonl` before `python run.py transcripts`.

**What is and isn't checked.** Only what resillm records. Nobody checks that you used no other tool,
or that you didn't hand-write what the agent was meant to. If you do, the only person who loses is you.

## Working on an exercise

```
python run.py start SPC-04 --variant py      # branch spc-04, SPC-04/tally/ (a copy of tally), document stubs, starter committed
python run.py test SPC-04                  # tally's tests and your acceptance tests
python run.py tally SPC-04                 # serve your copy on http://127.0.0.1:8080
python run.py check SPC-04                 # run the checks
python run.py submit SPC-04                # export transcripts, record metrics, commit, push, print the PR link
```

**Commit in this order**, because the checks read the history: the starter (`python run.py start` does it),
then your spec and acceptance tests on their own, then each run's agent output on its own, then any
hand fixes, then retrospectives. Hand fixes are allowed. They show in the history, and your reviewer
reads it.

## Where your work goes

| Yours to write and edit | |
|---|---|
| `SPC-04/spec.md`, `SPC-04/retro.md` and the rest | your specs, notes and retrospectives, in each exercise's folder. `python run.py start` creates them from `course/templates/` |
| `SPC-04/tally/` (or `SPC-06/dispatch/`) | the exercise's copy of the codebase. You and the agent change it; your acceptance tests go in its `acceptance/` folder |
| `SPC-04/transcripts/`, `SPC-04/metrics.json` | your runs' transcripts and metrics. `python run.py transcripts` and `python run.py spec-metrics` write them; commit them |
| `SPC-12/gate.toml` | where your own service is, for the gate |

| Leave alone | |
|---|---|
| the material in `SPC-01/`, `SPC-07/` and `SPC-09/` | the tickets, simulators and seeded spec those exercises give you |
| `course/` | the programme's part: the briefs, the checks, the tools behind `python run.py`, the codebases `start` copies (`course/targets/`) and the document templates. If something here looks wrong, ask; don't change it |
| `transcripts/`, `.resillm/` | resillm's live recordings and its config, written by `python run.py agent`. git ignores them; `python run.py transcripts` copies your runs into the exercise's folder |
| `run.py`, `.programme/` | the commands, and what `python run.py update` uses |

`python run.py` on its own lists every command.

## Keeping up to date

Now and then the programme fixes a check or clarifies a brief. `python run.py doctor` tells you when there's something new, and `python run.py update` brings it in: it changes only files you haven't touched, commits the update on `main`, and merges it into the branch you're on. Your code and write-ups are never changed; if a file you've edited also changed in the programme, it's left alone and listed. `python run.py update --dry-run` shows what it would do.

## Exercises

| Week | Exercise | Brief |
|---|---|---|
| 9 | SPC-01 · Rewrite the ticket | [course/briefs/SPC-01.md](course/briefs/SPC-01.md) |
| 9–10 | SPC-02 · First spec, first diff against intent | [course/briefs/SPC-02.md](course/briefs/SPC-02.md) |
| 10–11 | SPC-03 · Constraints with numbers | [course/briefs/SPC-03.md](course/briefs/SPC-03.md) |
| 11 | SPC-04 · Acceptance criteria first, as tests | [course/briefs/SPC-04.md](course/briefs/SPC-04.md) |
| 12 | SPC-05 · Decompose for several agent runs | [course/briefs/SPC-05.md](course/briefs/SPC-05.md) |
| 13 | SPC-06 · Specifying a change to legacy code | [course/briefs/SPC-06.md](course/briefs/SPC-06.md) |
| 13–14 | SPC-07 · Design note with trade-offs | [course/briefs/SPC-07.md](course/briefs/SPC-07.md) |
| 14–15 | SPC-08 · Specifying under ambiguity | [course/briefs/SPC-08.md](course/briefs/SPC-08.md) |
| 15 | SPC-09 · Reviewing someone else's spec | [course/briefs/SPC-09.md](course/briefs/SPC-09.md) |
| 16 | SPC-10 · Same spec, three runs | [course/briefs/SPC-10.md](course/briefs/SPC-10.md) |
| 16–17 | SPC-11 · Measuring your own specs | [course/briefs/SPC-11.md](course/briefs/SPC-11.md) |
| 17–18 | SPC-12 ★ · Gate: design note and spec for your service | [course/briefs/SPC-12.md](course/briefs/SPC-12.md) |

Every spec uses `course/templates/spec.md`: eight sections, none left out ("None, because …" is fine).
Every run that produces code gets a retrospective from `course/templates/retrospective.md`, with a gap code
per gap. Before you call a spec ready, go through the checklist:

- Could someone build a client against §5 before any code exists?
- Does every acceptance criterion have a way to fail?
- Is there at least one criterion for each unhappy path: bad input, wrong caller, concurrency, failure mid-way, retry?
- Does every constraint have a number or a clear yes/no test?
- Is every non-goal something a reasonable implementer might actually do?
- Is anything stated twice in different words (and therefore possibly in contradiction)?
- Would a new team member understand §2 without asking you?
- Does every open question have a default?

## How your specs are measured

No single number. `python run.py spec-metrics` writes `SPC-NN/metrics.json`, which your reviewer sees with
your documents:

- **per run**, from the transcript: model requests, prompts you typed, tool calls, tokens, cost;
- **your acceptance tests**: do they fail on the starter and pass now, and were they committed
  before the implementation;
- **runs to green**: how many runs had started when a commit first made your acceptance tests pass
  (fewer is a clearer spec; the history shows whether hand fixes did the work);
- **spec revisions**, **gap codes** from your retrospectives, and **files changed** against the
  starter (to read against your non-goals).

SPC-11 asks you to read these numbers critically.

## The rules, briefly

- **AI is on for implementation and off for retrospectives, intent notes, design notes and your own
  acceptance tests where a brief says so.** Nobody checks. The point is to find out what *you* left
  unsaid.
- **The checks are the floor, not the grade.** They check structure and run your tests. They can't
  tell whether a spec is good. Each brief says what they can't judge; your reviewer covers it.
- **Don't edit `course/`.** If you think a check is wrong, say so in
  your pull request, or use **Flag** on the exercise page of the website.
