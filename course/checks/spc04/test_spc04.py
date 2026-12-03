"""SPC-04 · Acceptance criteria first, as tests."""

from __future__ import annotations

from harness import common as c
from harness import layout, metrics

EX = "SPC-04"


def test_spec():
    c.started(EX)
    c.spec("SPC-04/spec.md", needs_test_file=layout.REPO / "SPC-04/tally/acceptance")


def test_retrospective_with_the_extra_column():
    c.retro("SPC-04/retro.md", extra_columns=("Did my test let a wrong implementation pass?",))


def test_acceptance_tests_fail_on_starter():
    c.acceptance_fail_on_starter(EX)


def test_acceptance_tests_pass_now():
    c.acceptance_pass_now(EX)


def test_tests_committed_first():
    c.tests_first(EX)


def test_acceptance_tests_not_changed_after_implementation():
    w = c.workdir(EX)
    o = metrics.test_order(EX, w)
    if not o.tests:
        c.fail("No acceptance tests are committed yet, so there is nothing to compare.")
    if o.test_edits_after_impl:
        c.fail(f"Your acceptance tests changed in {o.test_edits_after_impl} commit(s) after the implementation started.\n"
               "The brief says the agent must not modify them, and they're your statement of intent. If you changed them "
               "yourself, on purpose, say what and why in the pull request; the reviewer reads the history.")


def test_existing_behaviour_kept():
    c.own_tests_still_pass(EX)


def test_agent_run_recorded():
    c.transcripts(EX, 1)


def test_metrics_recorded():
    c.transcripts(EX, 1)
    c.metrics_recorded(EX)
