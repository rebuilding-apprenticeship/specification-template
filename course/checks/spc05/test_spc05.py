"""SPC-05 · Decompose for several agent runs."""

from __future__ import annotations

import re

from harness import acceptance as acc
from harness import common as c
from harness import docs, layout
from harness import markdown as md

EX = "SPC-05"


def _parts() -> list[int]:
    rows, found = docs.table_rows(layout.REPO / "SPC-05/plan.md", "parts", ["part", "delivers", "interface"], 3)
    c.problems(found)
    nums = sorted({int(m.group()) for r in rows if (m := re.search(r"\d+", r.get("part", "")))})
    if not 3 <= len(nums) <= 6:
        c.fail(f"SPC-05/plan.md lists {len(nums)} part(s); the brief asks for 3 to 6.")
    return nums


def test_plan():
    _parts()
    c.doc("SPC-05/plan.md", "decomposition-plan.md", ["Order and why", "Dependency diagram", "Rules every part shares"])


def test_a_spec_per_part():
    found = []
    for n in _parts():
        found += docs.spec_problems(layout.REPO / f"SPC-05/parts/part-{n}.md")
    c.problems(found)


def test_acceptance_tests_per_part():
    variant = c.started(EX)
    files = acc.test_files(c.workdir(EX) / "acceptance", variant)
    have = {int(m.group(1)) for f in files if (m := acc.PART.search(f.name))}
    missing = [n for n in _parts() if n not in have]
    if missing:
        example = "acceptance/test_part2_quotes.py" if variant == "py" else "acceptance/part2-quotes.test.ts"
        c.fail(f"No acceptance test file for part(s) {missing}. Name each part's files after it, e.g. {example}.")


def test_acceptance_tests_fail_on_starter():
    c.acceptance_fail_on_starter(EX)


def test_acceptance_tests_pass_after_the_last_merge():
    c.acceptance_pass_now(EX)


def test_each_parts_tests_committed_before_its_implementation():
    c.tests_first(EX)


def test_existing_behaviour_kept():
    c.own_tests_still_pass(EX)


def test_merge_log():
    rows, found = docs.table_rows(layout.REPO / "SPC-05/merge-log.md", "", ["part", "merged"], len(_parts()))
    c.problems(found)


def test_retrospective_with_seams():
    c.retro("SPC-05/retro.md")
    c.doc("SPC-05/retro.md", "retrospective-seams.md", ["Seams"])


def test_a_run_per_part():
    c.transcripts(EX, max(3, len(_parts())))


def test_metrics_recorded():
    c.transcripts(EX, 3)
    c.metrics_recorded(EX)
