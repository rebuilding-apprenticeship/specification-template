"""SPC-03 · Constraints with numbers."""

from __future__ import annotations

import re

from harness import common as c
from harness import docs, layout
from harness import markdown as md

EX = "SPC-03"
CLASSES = {"performance": ("performance", "latency", "p99", "throughput"), "security": ("security", "privacy", "pii", "admin"),
           "compatibility": ("compatib", "/accounts", "mobile"), "operational": ("operational", "infrastructure", "dependenc", "index")}
RESULTS = ("met", "missed", "not checkable")


def test_spec_constraints_each_have_a_check():
    c.started(EX)
    c.spec("SPC-03/spec.md", constraint_checks=True, needs_test_file=layout.REPO / "SPC-03/tally/acceptance")


def test_spec_covers_the_four_constraint_classes():
    text = docs.read(layout.REPO / "SPC-03/spec.md") or ""
    cons = next((s for s in md.sections(text) if "constraint" in md.norm(s.title)), None)
    body = (cons.text if cons else "").lower()
    missing = [k for k, words in CLASSES.items() if not any(w in body for w in words)]
    if missing:
        c.fail(f"SPC-03/spec.md §4 doesn't cover: {', '.join(missing)}. The brief asks for performance, security, compatibility and operational constraints.")
    if not re.search(r"\d", body):
        c.fail("SPC-03/spec.md §4 has no numbers at all. Constraints with numbers is the point of this exercise.")


def test_constraint_verification_table():
    rows, found = docs.table_rows(layout.REPO / "SPC-03/constraint-verification.md", "", ["constraint", "check", "result", "evidence"], 4)
    for r in rows:
        result = next(v for k, v in r.items() if k == "result").lower()
        if not any(x in result for x in RESULTS):
            found.append(f"SPC-03/constraint-verification.md: result '{result}' should be one of: {', '.join(RESULTS)}.")
    c.problems(found)


def test_retrospective():
    c.retro("SPC-03/retro.md")


def test_acceptance_tests_fail_on_starter():
    c.acceptance_fail_on_starter(EX)


def test_acceptance_tests_pass_now():
    c.acceptance_pass_now(EX)


def test_tests_committed_first():
    c.tests_first(EX)


def test_existing_api_unchanged():
    """The compatibility constraint, as far as tally's own tests describe the existing API."""
    c.own_tests_still_pass(EX)


def test_agent_run_recorded():
    c.transcripts(EX, 1)


def test_metrics_recorded():
    c.transcripts(EX, 1)
    c.metrics_recorded(EX)
