# SPC-06 checks · Specifying a change to legacy code

Run with `python run.py check SPC-06`.

| Check | What it verifies |
|---|---|
| `test_behaviour_note` | note sections filled in, naming characterisation tests |
| `test_characterisation_tests_pass_on_the_legacy_code` | your characterisation tests pass on the starter |
| `test_characterisation_tests_still_pass` | and on the changed code |
| `test_spec_protects_what_must_not_change` | template structure; §6 names a test file |
| `new rule: red on starter, green now, tests first` | the acceptance tests in `acceptance/` |
| `test_existing_tests_still_pass` | dispatch's own (thin) tests still pass |
| `test_retrospective_and_refactor_note, test_agent_run_recorded, test_metrics_recorded` | as named; metrics include lines changed per file |

**Cannot judge:** whether the note found what callers depend on (tie-breaking, the 'last 24 hours' window, the manual fallback, urgent jobs), whether characterisation tests describe the code rather than wishes, and whether the change is minimal. The reviewer's hidden 'must not change' probes run after submission. Your reviewer covers these.
