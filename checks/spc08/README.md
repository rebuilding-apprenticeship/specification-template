# SPC-08 checks · Specifying under ambiguity

Run with `python run.py check SPC-08`.

| Check | What it verifies |
|---|---|
| `test_ranked_questions` | three to six ranked questions with why each matters |
| `test_questions_committed_before_the_spec` | `questions.md` committed before `spec-v1.md` |
| `test_stakeholder_session_written_up` | Q&A and the late fact |
| `test_specs_before_and_after_the_late_fact` | both specs follow the template; defaults for every open question |
| `test_retrospective_with_the_extra_column` | 'Was this a question I should have asked?' |
| `acceptance: red on starter, green now, tests first; tally's tests; two runs; metrics` | as in every build exercise |

**Cannot judge:** which questions mattered, what you could have decided yourself, and whether the spec's structure made the late fact cheap to absorb. Your reviewer covers these.
