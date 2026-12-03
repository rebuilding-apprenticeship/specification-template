"""SPC-07 · Design note with trade-offs."""

from __future__ import annotations

from harness import common as c
from harness import design, docs, layout

EX = "SPC-07"


def test_design_note_structure():
    c.started(EX)
    c.problems(design.note_problems(layout.REPO / "SPC-07/design-note.md", min_options=3, words=1500))


def test_prototypes():
    c.problems(design.prototype_problems(layout.REPO / "SPC-07", layout.REPO / "SPC-07/design-note.md", lo=1, hi=2))


def test_spec_for_the_recommended_option():
    c.spec("SPC-07/spec.md")


def test_prototype_runs_recorded():
    c.transcripts(EX, 1)


def test_metrics_recorded():
    c.transcripts(EX, 1)
    c.metrics_recorded(EX)
