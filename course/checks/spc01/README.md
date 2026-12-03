# SPC-01 checks · Rewrite the ticket

Run with `python run.py check SPC-01`.

| Check | What it verifies |
|---|---|
| `test_run1_retrospective` | `run1-retro.md` has a Gaps table (two or more filled rows, each with a valid gap code) and the five summary lines |
| `test_ticket1_spec` | `ticket1-spec.md` follows the template (header, eight sections in your words, defaults for open questions) and §6 names an existing acceptance test file |
| `test_ticket2_and_3_specs_with_questions` | tickets 2 and 3 follow the template and each has three questions with defaults |
| `test_reflection` | `reflection.md` is non-empty and at most 200 words |
| `test_acceptance_tests_fail_on_starter` | your acceptance tests, run on a fresh copy of the starter, fail |
| `test_acceptance_tests_pass_now` | they pass on `SPC-01/tally/` |
| `test_tests_committed_first` | git history: the tests were first committed with no implementation files, and implementation followed |
| `test_existing_behaviour_kept` | tally's own tests, as shipped, pass on your code |
| `test_two_agent_runs_recorded` | `SPC-01/transcripts/` has SPC-01-r1 and -r2, each a valid resillm transcript with model requests, plus the Markdown export |
| `test_metrics_recorded` | `metrics.json` exists and covers the same runs |

**Cannot judge:** whether the questions for tickets 2 and 3 are the right ones, whether ticket 1's spec captures what an export needs (formats, ranges, ownership, large exports, quoting), and whether the retrospective is honest. Your reviewer covers these.
