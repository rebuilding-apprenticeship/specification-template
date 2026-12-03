# SPC-07 checks · Design note with trade-offs

Run with `python run.py check SPC-07`.

| Check | What it verifies |
|---|---|
| `test_design_note_structure` | summary, problem, constraints, three named options each with how it works / costs / failure modes / operational burden, recommendation, what would change our mind, prototypes, open questions; at most 1,500 words |
| `test_prototypes` | one or two `prototypes/pN/` folders, each README marked throwaway, each mentioned in the note |
| `test_spec_for_the_recommended_option` | template structure |
| `test_prototype_runs_recorded, test_metrics_recorded` | prototype runs exported; metrics up to date |

**Cannot judge:** the decision: fairness to rejected options, whether the prototypes tested the riskiest assumption, whether the recommendation follows, and whether the spec matches the note. Your reviewer covers these.
