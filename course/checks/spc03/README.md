# SPC-03 checks · Constraints with numbers

Run with `python run.py check SPC-03`.

| Check | What it verifies |
|---|---|
| `test_spec_constraints_each_have_a_check` | template structure; every §4 bullet ends with `Check:`; §6 names a test file |
| `test_spec_covers_the_four_constraint_classes` | §4 mentions performance, security, compatibility and operational constraints, with numbers |
| `test_constraint_verification_table` | four or more rows with constraint, check, result (met / missed / not checkable) and evidence |
| `test_retrospective` | retrospective structure |
| `acceptance: red on starter, green now, tests first` | as in every build exercise |
| `test_existing_api_unchanged` | tally's shipped tests pass on your code: the existing `/accounts` behaviour they describe is intact |
| `test_agent_run_recorded, test_metrics_recorded` | a run exported; metrics up to date |

**Cannot judge:** whether the numbers are justified, whether the timing tests are meaningful on another machine, whether the log rule keeps personal data out (email is personal data; an account ID may be), and whether the agent met one constraint by breaking another. Your reviewer covers these.
