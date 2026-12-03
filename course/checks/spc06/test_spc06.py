"""SPC-06 · Specifying a change to legacy code."""

from __future__ import annotations

import re

from harness import common as c
from harness import docs, layout

EX = "SPC-06"


def test_behaviour_note():
    c.doc("SPC-06/behaviour-note.md", "behaviour-note.md", ["How assignment works today", "Behaviours callers depend on"], 30)
    text = docs.read(layout.REPO / "SPC-06/behaviour-note.md") or ""
    if not re.search(r"characterisation/\S+|test_\w+|\.test\.ts", text):
        c.fail("SPC-06/behaviour-note.md: each behaviour callers depend on should name the characterisation test that locks it.")


def test_characterisation_tests_pass_on_the_legacy_code():
    c.characterisation_pass_on_starter(EX, c.workdir(EX))


def test_characterisation_tests_still_pass():
    c.characterisation_pass_now(EX, c.workdir(EX))


def test_spec_protects_what_must_not_change():
    c.spec("SPC-06/spec.md", needs_test_file=layout.REPO / "SPC-06/dispatch/acceptance")


def test_new_rule_tests_fail_on_starter():
    c.acceptance_fail_on_starter(EX)


def test_new_rule_tests_pass_now():
    c.acceptance_pass_now(EX)


def test_tests_committed_first():
    c.tests_first(EX)


def test_existing_tests_still_pass():
    c.own_tests_still_pass(EX)


def test_retrospective_and_refactor_note():
    c.retro("SPC-06/retro.md")
    c.doc("SPC-06/refactor-later.md", "refactor-later.md", ["What", "Why not in this change", "What I would need first"])


def test_agent_run_recorded():
    c.transcripts(EX, 1)


def test_metrics_recorded():
    c.transcripts(EX, 1)
    c.metrics_recorded(EX)
