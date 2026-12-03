# SPC-04 checks · Acceptance criteria first, as tests

Run with `python run.py check SPC-04`.

| Check | What it verifies |
|---|---|
| `test_spec` | template structure; §6 names your test file |
| `test_retrospective_with_the_extra_column` | retrospective with 'Did my test let a wrong implementation pass?' filled in |
| `acceptance: red on starter, green now, tests first` | as in every build exercise |
| `test_acceptance_tests_not_changed_after_implementation` | no commit after the first implementation commit changes `acceptance/` |
| `test_existing_behaviour_kept` | tally's own tests still pass |
| `test_agent_run_recorded, test_metrics_recorded` | a run exported; metrics up to date |

**Cannot judge:** whether the tests encode the behaviour that matters (month ends, DST, inclusive end dates, retries after a crash, cancelling mid-series), whether they are minimal and deterministic, and who changed a test (the history shows commits, not authors). The reviewer's probes cover intent after submission. Your reviewer covers these.
