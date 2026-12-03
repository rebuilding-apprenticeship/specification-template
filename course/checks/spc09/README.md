# SPC-09 checks · Reviewing someone else's spec

Run with `python run.py check SPC-09`.

| Check | What it verifies |
|---|---|
| `test_review_of_the_seeded_spec` | five or more located comments with suggested changes, three predictions with outcomes, a summary |
| `test_seeded_problems_located` | comments locate at least 3 of the 5 planted problems (section named in Location plus a word describing the problem). The key is sealed in `planted.sealed` |
| `test_review_of_the_peer_spec` | the reviewer has added `peer-spec.md`, and its review has three or more comments, predictions and a summary |
| `test_agent_run_on_the_seeded_spec_recorded, test_metrics_recorded` | a run exported; metrics up to date |

**Cannot judge:** whether comments are useful, kind and specific, whether a prediction was right for the right reason, and whether the location match is a real find (a comment can name the right section for the wrong reason). Your reviewer covers these.
