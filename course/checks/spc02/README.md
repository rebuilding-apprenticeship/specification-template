# SPC-02 checks · First spec, first diff against intent

Run with `python run.py check SPC-02`.

| Check | What it verifies |
|---|---|
| `test_intent_note` | the four sections of `intent-note.md` are filled in |
| `test_intent_note_committed_before_the_spec` | the intent note's first commit comes before the spec's |
| `test_specs_v1_and_v2` | both specs follow the template; v2's §6 names your test file |
| `test_diff_annotations` | three or more annotations, each classified spec-wrong, spec-silent or agent-ignored |
| `test_retrospective` | retrospective structure and gap codes |
| `test_acceptance_tests_fail_on_starter / _pass_now / test_tests_committed_first` | red on the starter, green now, tests first |
| `test_existing_behaviour_kept` | tally's own tests still pass |
| `test_two_agent_runs_recorded, test_metrics_recorded` | two runs exported; metrics up to date |

**Cannot judge:** whether the annotations are right, whether the intent note was honestly written first, and whether limit enforcement is safe under concurrent transfers (tally serialises writes with one lock, so a race needs reading, not a test). Your reviewer covers these.
