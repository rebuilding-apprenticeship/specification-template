# SPC-05 checks · Decompose for several agent runs

Run with `python run.py check SPC-05`.

| Check | What it verifies |
|---|---|
| `test_plan` | 3 to 6 parts with deliverable and interface; order, diagram and shared-rules sections |
| `test_a_spec_per_part` | `parts/part-N.md` per part, each following the template |
| `test_acceptance_tests_per_part` | an acceptance test file named after every part |
| `acceptance: red on starter, green after the last merge` | all parts' tests together |
| `test_each_parts_tests_committed_before_its_implementation` | per part: tests first committed without implementation files, followed by an implementation commit |
| `test_existing_behaviour_kept, test_merge_log, test_retrospective_with_seams` | as named |
| `test_a_run_per_part, test_metrics_recorded` | a run per part (three minimum); metrics up to date |

**Cannot judge:** whether the split is by capability, whether shared rules are stated once, whether the seams analysis is right, and what happens when the rates service is down if no part says. Your reviewer covers these.
