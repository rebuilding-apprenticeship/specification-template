"""Design notes (SPC-07, SPC-12) and throwaway prototypes."""

from __future__ import annotations

import re
from pathlib import Path

from harness import docs
from harness import markdown as md
from harness.layout import words

FIELDS = ("How it works", "Costs", "Failure modes", "Operational burden")
SECTIONS = ("Summary", "Problem", "Constraints", "Recommendation", "What would change our mind", "Open questions")


def note_problems(path: Path, min_options: int, words_limit: int | None = None, words: int | None = None) -> list[str]:
    limit = words_limit or words
    found = docs.filled_sections(path, "design-note.md", list(SECTIONS), 5)
    text = docs.read(path)
    if text is None:
        return found
    name = docs.rel(path)
    secs = md.sections(text)
    options = [s for s in secs if s.level == 3 and re.match(r"option\b", s.title.strip(), re.I) and "<name>" not in s.title]
    if len(options) < min_options:
        found.append(f"{name}: {len(options)} option(s) under '## Options' with a name; expected at least {min_options} "
                     "('### Option A: <name>', …).")
    for o in options:
        body = o.text
        for f in FIELDS:
            m = re.search(rf"\*\*{f}:\*\*\s*(.*?)(?=\n\*\*|\Z)", body, re.S)
            if not m or _words(m.group(1)) < 4:
                found.append(f"{name}: '{o.title}' needs '{f}:' filled in.")
    if limit:
        found += docs.word_limit(path, limit)
    return found


def _words(text: str) -> int:
    return words(md.strip_comments(text))


def prototype_problems(exdir: Path, note: Path, lo: int, hi: int) -> list[str]:
    protos = sorted(p for p in (exdir / "prototypes").glob("p*") if p.is_dir()) if (exdir / "prototypes").is_dir() else []
    found = []
    if not lo <= len(protos) <= hi:
        found.append(f"{docs.rel(exdir)}/prototypes/ has {len(protos)} prototype folder(s) (p1, p2); the brief allows {lo} to {hi}.")
    text = (docs.read(note) or "").lower()
    for p in protos:
        readme = p / "README.md"
        body = docs.read(readme) or ""
        if "throwaway" not in body.lower():
            found.append(f"{docs.rel(readme)} should say plainly that this is THROWAWAY code, and which assumption it tests.")
        if p.name.lower() not in text and f"prototypes/{p.name}" not in text:
            found.append(f"The design note's Prototypes section doesn't mention {p.name} and its result.")
    return found
