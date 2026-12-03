"""SPC-09 · Reviewing someone else's spec."""

from __future__ import annotations

import re
from pathlib import Path

from harness import common as c
from harness import docs, layout
from harness import markdown as md
from harness.sealed import unseal

EX = "SPC-09"
SEALED = Path(__file__).parent / "planted.sealed"


def _review(name: str, min_comments: int) -> list[dict]:
    path = layout.REPO / "SPC-09" / name
    comments, found = docs.table_rows(path, "comments", ["location", "problem", "suggested change"], min_comments)
    _, p = docs.table_rows(path, "predictions", ["prediction", "what the agent did", "right"], 3)
    found += p
    found += docs.filled_sections(path, "spec-review.md", ["Summary for the author"], 10)
    c.problems(found)
    return comments


def test_review_of_the_seeded_spec():
    c.started(EX)
    _review("review-seeded.md", 5)


def test_seeded_problems_located():
    """How many of the seeded spec's planted problems your comments locate. The floor is 3 of 5."""
    comments = _review("review-seeded.md", 5)
    planted = unseal(SEALED)["problems"]
    hit = 0
    for p in planted:
        for r in comments:
            where = md.norm(next(v for k, v in r.items() if "location" in k))
            what = md.norm(" ".join(r.values()))
            if any(md.norm(s) in f" {where} " or md.norm(s) in where.split() for s in p["sections"]) and \
               any(md.norm(k) in what for k in p["keywords"]):
                hit += 1
                break
    if hit < 3:
        c.fail(f"Your comments locate {hit} of the {len(planted)} problems planted in seeded-spec.md (the floor is 3).\n"
               "A comment counts when its Location names the section the problem is in (e.g. §4) and it says what is wrong.\n"
               "Go through the §3.1 checklist section by section, and compare sections with each other.")


def test_review_of_the_peer_spec():
    if not (layout.REPO / "SPC-09/peer-spec.md").exists():
        c.fail("SPC-09/peer-spec.md isn't here yet. Your reviewer adds it (a cohort peer's spec, anonymised) when you start.")
    _review("review-peer.md", 3)


def test_agent_run_on_the_seeded_spec_recorded():
    c.transcripts(EX, 1)


def test_metrics_recorded():
    c.transcripts(EX, 1)
    c.metrics_recorded(EX)
