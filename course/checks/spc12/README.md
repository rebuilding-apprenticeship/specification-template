# SPC-12 checks · Gate: design note and spec for your service

Run with `python run.py check SPC-12`.

| Check | What it verifies |
|---|---|
| `test_gate_config` | `gate.toml` names an existing git repository and base commit, acceptance and implementation paths and a test command |
| `test_design_note` | two or more options with all four fields; at most 1,500 words |
| `test_spec_with_checkable_constraints` | template structure; every §4 bullet has `Check:` |
| `test_acceptance_tests_fail_at_base` | the test command fails on `base` with today's acceptance test folders copied in |
| `test_acceptance_tests_pass_now` | the test command passes in the repository |
| `test_tests_committed_first` | in your service's history after `base`: tests first, on their own, then implementation |
| `test_verification_report, test_retrospective_and_observation` | as named |
| `test_agent_runs_recorded, test_metrics_recorded` | runs exported; metrics up to date with the run budget of 8 |

**Cannot judge:** nearly everything the gate is about: probes, constraints being met, deployment, the 48-hour observation. These checks are generic: they know your repository only through `gate.toml` and your test command. Your reviewer covers these.
