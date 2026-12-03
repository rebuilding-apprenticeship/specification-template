"""SPC-11 · Measuring your own specs."""

from __future__ import annotations

import difflib
import re

from harness import common as c
from harness import docs, layout
from harness import markdown as md

TRACK_CHECKLIST = [
    "Could someone build a client against §5 before any code exists?",
    "Does every acceptance criterion have a way to fail?",
    "Is there at least one criterion for each unhappy path: bad input, wrong caller, concurrency, failure mid-way, retry?",
    "Does every constraint have a number or a clear yes/no test?",
    "Is every non-goal something a reasonable implementer might actually do?",
    "Is anything stated twice in different words (and therefore possibly in contradiction)?",
    "Would a new team member understand §2 without asking you?",
    "Does every open question have a default?",
]


def test_dashboard_generated():
    if not (layout.REPO / "SPC-11/dashboard.md").exists():
        c.fail("SPC-11/dashboard.md doesn't exist. Run python run.py spec-dashboard: it collects every exercise's metrics and gap codes.")


def test_analysis():
    c.doc("SPC-11/analysis.md", "spec-analysis.md",
          ["three most frequent gap types", "Which metric", "Where the metrics and I disagree", "What I will do differently"], 40)
    text = docs.read(layout.REPO / "SPC-11/analysis.md") or ""
    if len(set(re.findall(r"\bG-[A-Z]+\b", text))) < 3:
        c.fail("SPC-11/analysis.md: section 1 should name your three most frequent gap codes (G-…), each with an example.")


def test_personal_checklist():
    text = md.strip_comments(docs.read(layout.REPO / "SPC-11/checklist.md") or "")
    items = [m.group(1).strip() for m in re.finditer(r"^\s*(?:\d+[.)]|[-*])\s+(.+)$", text, re.M) if len(m.group(1).split()) >= 3]
    if not 3 <= len(items) <= 7:
        c.fail(f"SPC-11/checklist.md has {len(items)} item(s); the brief asks for at most seven (and at least three).")
    copies = [i for i in items if max(difflib.SequenceMatcher(None, i.lower(), t.lower()).ratio() for t in TRACK_CHECKLIST) > 0.75]
    if copies:
        c.fail(f"These checklist items are close copies of the track checklist (§3.1): {copies}.\n"
               "Your checklist is what *you* need to check, from your own data. Make each one specific to your gaps.")
