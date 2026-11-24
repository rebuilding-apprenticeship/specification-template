"""SPC-02 · First spec, first diff against intent."""

from __future__ import annotations

from harness import common as c
from harness import docs, layout

EX = "SPC-02"
CLASSES = ("spec-wrong", "spec-silent", "agent-ignored")


def test_intent_note():
    c.doc("SPC-02/intent-note.md", "intent-note.md",
          ["What I want to be true", "What day means", "What counts as spending", "What happens to refunds"])


def test_intent_note_committed_before_the_spec():
    c.started(EX)
    c.committed_before("SPC-02/intent-note.md", "SPC-02/spec-v1.md",
                       "The intent note is written and committed before the spec, so it records what you wanted before you saw any code.")


def test_specs_v1_and_v2():
    found = docs.spec_problems(layout.REPO / "SPC-02/spec-v1.md")
    found += docs.spec_problems(layout.REPO / "SPC-02/spec-v2.md", needs_test_file=layout.REPO / "SPC-02/tally/acceptance")
    c.problems(found)


def test_diff_annotations():
    rows, found = docs.table_rows(layout.REPO / "SPC-02/diff-annotations.md", "", ["where", "code does", "intent", "classification"], 3)
    for r in rows:
        cls = next(v for k, v in r.items() if "classification" in k).lower()
        if not any(x in cls.replace(" ", "-") for x in CLASSES):
            found.append(f"SPC-02/diff-annotations.md: classification '{cls}' should be one of {', '.join(CLASSES)}.")
    c.problems(found)


def test_retrospective():
    c.retro("SPC-02/retro-run1.md")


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
