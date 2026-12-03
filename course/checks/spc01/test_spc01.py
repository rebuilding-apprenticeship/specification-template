"""SPC-01 · Rewrite the ticket. What the checks verify is in README.md, and what they can't judge."""

from __future__ import annotations

from harness import common as c
from harness import docs, layout
from harness import markdown as md

EX = "SPC-01"


def test_run1_retrospective():
    c.retro("SPC-01/run1-retro.md")


def test_ticket1_spec():
    c.started(EX)
    c.spec("SPC-01/ticket1-spec.md", needs_test_file=layout.REPO / "SPC-01/tally/acceptance")


def test_ticket2_and_3_specs_with_questions():
    found = []
    for n in (2, 3):
        path = layout.REPO / f"SPC-01/ticket{n}-spec.md"
        found += docs.spec_problems(path)
        rows, p = docs.table_rows(path, "questions for the ticket", ["question", "default"], 3)
        found += p
    c.problems(found)


def test_reflection():
    c.problems(docs.word_limit(layout.REPO / "SPC-01/reflection.md", 200))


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
