"""SPC-08 · Specifying under ambiguity."""

from __future__ import annotations

from harness import common as c
from harness import docs, layout

EX = "SPC-08"


def test_ranked_questions():
    rows, found = docs.table_rows(layout.REPO / "SPC-08/questions.md", "", ["rank", "question", "why it matters"], 3)
    c.problems(found)
    if len(rows) > 6:
        c.fail(f"SPC-08/questions.md has {len(rows)} questions; you may ask at most six.")


def test_questions_committed_before_the_spec():
    c.started(EX)
    c.committed_before("SPC-08/questions.md", "SPC-08/spec-v1.md",
                       "Write, rank and commit your questions before the stakeholder session, and so before the spec.")


def test_stakeholder_session_written_up():
    c.doc("SPC-08/stakeholder-chat.md", "stakeholder-chat.md", ["Questions and answers", "The late fact"])


def test_specs_before_and_after_the_late_fact():
    found = docs.spec_problems(layout.REPO / "SPC-08/spec-v1.md")
    found += docs.spec_problems(layout.REPO / "SPC-08/spec-v2.md", needs_test_file=layout.REPO / "SPC-08/tally/acceptance")
    c.problems(found)


def test_retrospective_with_the_extra_column():
    c.retro("SPC-08/retro.md", extra_columns=("Was this a question I should have asked?",))


def test_acceptance_tests_fail_on_starter():
    c.acceptance_fail_on_starter(EX)


def test_acceptance_tests_pass_now():
    c.acceptance_pass_now(EX)


def test_tests_committed_first():
    c.tests_first(EX)


def test_existing_behaviour_kept():
    c.own_tests_still_pass(EX)


def test_two_agent_runs_recorded():
    c.transcripts(EX, 2)


def test_metrics_recorded():
    c.transcripts(EX, 2)
    c.metrics_recorded(EX)
