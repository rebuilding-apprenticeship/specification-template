# SPC-10 checks · Same spec, three runs

Run with `python run.py check SPC-10`.

| Check | What it verifies |
|---|---|
| `test_round_one_runs_exist` | `runs/r1` to `r4` exist |
| `test_one_round_one_run_used_a_different_model` | the transcripts of runs 1 to 4 show at least two models |
| `test_acceptance_tests_fail_on_starter` | `SPC-10/acceptance/` fails on the starter |
| `test_differences_table` | two or more complete rows; round 2 written up |
| `test_revised_spec, test_round_two_runs, test_reflection, test_metrics_recorded` | spec-v2 structure; seven runs; at most 200 words; metrics (with each run's acceptance result) up to date |

**Cannot judge:** whether differences are real, whether accepted variation is acceptable, and whether the revision over-constrains. Pass rates per run are recorded, not required. Your reviewer covers these.
