"""Structural checks on specs, retrospectives and other documents. Each returns a list of problems in
plain words; an empty list means the structure is there. None of them judge whether the content is good."""

from __future__ import annotations

import re
from pathlib import Path

from harness import markdown as md
from harness.layout import COURSE, REPO, words

SPEC_SECTIONS = [
    ("1. Goal", ("goal",)),
    ("2. Context", ("context",)),
    ("3. Non-goals", ("non goals", "nongoals", "non-goals")),
    ("4. Constraints", ("constraints",)),
    ("5. Interfaces", ("interfaces", "interface")),
    ("6. Acceptance criteria", ("acceptance",)),
    ("7. Verification plan", ("verification",)),
    ("8. Open questions", ("open questions",)),
]
HEADER_FIELDS = ("Author", "Date", "Status", "Estimated size")
GAP_CODES = ("G-EDGE", "G-CONS", "G-IFACE", "G-SCOPE", "G-CTX", "G-AMBIG", "G-CONTRA", "G-ACCEPT", "G-OPS")
GAP_CODE = re.compile(r"\bG-[A-Z]+\b")
NONE_BECAUSE = re.compile(r"\bnone\b[^.\n]*\bbecause\b", re.I)
SUMMARY_LINES = ("Gaps I could have predicted", "Gaps I could not have predicted", "What the agent did that I didn't ask for",
                 "What I changed in the spec for the next run", "One habit to keep")


def template(name: str) -> str:
    return (COURSE / "templates" / name).read_text(encoding="utf-8")


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def read(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.exists() else None


def _section(secs, keywords):
    """Spec sections are '## N. Title'; match on the title words."""
    for s in secs:
        if s.level >= 2 and any(md.norm(k) in md.norm(s.title) for k in keywords):
            return s
    return None


def spec_problems(path: Path, *, constraint_checks: bool = False, needs_test_file: Path | None = None) -> list[str]:
    """The spec has the template's header and eight sections, each in the author's words. Optionally:
    every §4 bullet names a check, and §6 names an existing test file under needs_test_file."""
    name = rel(path)
    text = read(path)
    if text is None:
        return [f"{name} doesn't exist yet. Start it from course/templates/spec.md (python run.py start creates it)."]
    tmpl = template("spec.md")
    problems = []
    if re.search(r"^# Spec:\s*<", text, re.M) or not re.search(r"^# Spec:\s*\S", text, re.M):
        problems.append(f"{name}: the title line should read '# Spec: <short imperative title>' with your title.")
    for f in HEADER_FIELDS:
        m = re.search(rf"\*\*{f}:\*\*\s*([^*\n]*)", text)
        if not m or not m.group(1).strip() or "<" in m.group(1):
            problems.append(f"{name}: the header field '{f}' is missing or still a placeholder.")
    secs = md.sections(text)
    tsecs = md.sections(tmpl)
    for label, keys in SPEC_SECTIONS:
        s = _section(secs, keys)
        if s is None:
            problems.append(f"{name}: section '## {label}' is missing. Every section stays; write 'None, because …' if it doesn't apply.")
            continue
        own = md.own_words(s, _section(tsecs, keys).text)
        if not own:
            problems.append(f"{name}: section '{label}' is empty. Write it, or 'None, because …'.")
    nongoals = _section(secs, SPEC_SECTIONS[2][1])
    if nongoals and md.own_words(nongoals) and not NONE_BECAUSE.search(nongoals.text) and not md.list_items(nongoals):
        problems.append(f"{name}: §3 Non-goals should be a list, one non-goal per item (or 'None, because …').")
    oq = _section(secs, SPEC_SECTIONS[7][1])
    if oq and md.own_words(oq) and not NONE_BECAUSE.search(oq.text):
        items = md.list_items(oq) or [r for r in (l.strip() for l in oq.lines) if r.startswith("|") and not set(r) <= set("|-: ")][1:]
        no_default = [i for i in items if not re.search(r"default", i, re.I)]
        if not items:
            problems.append(f"{name}: §8 Open questions should list each question with 'Default: …', or say 'None, because …'.")
        elif no_default:
            problems.append(f"{name}: §8 has {len(no_default)} open question(s) without a default, e.g. '{no_default[0][:70]}'. "
                            "Every open question needs 'Default: <what you will assume>'.")
    if constraint_checks:
        cons = _section(secs, SPEC_SECTIONS[3][1])
        bullets = md.list_items(cons) if cons else []
        missing = [b for b in bullets if not re.search(r"\bcheck\s*:", b, re.I)]
        if cons and not bullets:
            problems.append(f"{name}: §4 Constraints should be a list, one constraint per bullet, each ending 'Check: …'.")
        for b in missing:
            problems.append(f"{name}: constraint without a check: '{b[:80]}'. End it with 'Check: <the test or measurement that could fail>'.")
    if needs_test_file is not None:
        acc = _section(secs, SPEC_SECTIONS[5][1])
        named = re.findall(r"[\w./-]+(?:\.py|\.ts)\b", acc.text if acc else "")
        exists = [n for n in named if any(p.exists() for p in (needs_test_file / n, needs_test_file.parent / n, REPO / n))
                  or any(needs_test_file.rglob(Path(n).name))]
        if not exists:
            problems.append(f"{name}: §6 should name your executable acceptance test file(s) (e.g. acceptance/test_….py); "
                            f"none of the files it names exist under {rel(needs_test_file)}.")
    return problems


def retro_problems(path: Path, extra_columns: tuple[str, ...] = (), min_rows: int = 2) -> list[str]:
    """Gaps table with a gap code per row (and any extra columns), and the five summary lines."""
    name = rel(path)
    text = read(path)
    if text is None:
        return [f"{name} doesn't exist yet. Start it from course/templates/retrospective.md."]
    problems = []
    secs = md.sections(text)
    gaps = md.find(secs, "gaps")
    rows = md.table(gaps) if gaps else []
    if not gaps or not rows:
        return [f"{name}: no '## Gaps' table found. Keep the table from the template and fill one row per gap."]
    header = list(rows[0].keys())
    code_col = next((h for h in header if "gap code" in h or h == "code"), None)
    if code_col is None:
        problems.append(f"{name}: the Gaps table has no 'Gap code' column.")
    for col in extra_columns:
        if not any(md.norm(col) in h for h in header):
            problems.append(f"{name}: the Gaps table needs the column '{col}' for this exercise.")
    filled = [r for r in rows if sum(md.filled(v) for k, v in r.items() if k not in ("", "#")) >= 3]
    if len(filled) < min_rows:
        problems.append(f"{name}: {len(filled)} gap(s) filled in; expected at least {min_rows}. A run always leaves something unsaid.")
    for r in filled:
        n = r.get("", r.get("#", "?"))
        codes = GAP_CODE.findall(r.get(code_col, "")) if code_col else []
        bad = [c for c in codes if c not in GAP_CODES]
        if not codes:
            problems.append(f"{name}: gap {n} has no gap code. Use one of {', '.join(GAP_CODES)}.")
        elif bad:
            problems.append(f"{name}: gap {n} has unknown code(s) {bad}. The codes are {', '.join(GAP_CODES)}.")
        for col in extra_columns:
            key = next((h for h in r if md.norm(col) in h), None)
            if key and not md.filled(r[key]):
                problems.append(f"{name}: gap {n}: '{col}' is empty.")
    for label in SUMMARY_LINES:
        m = re.search(rf"\*\*{re.escape(label)}[^*\n]*:\*\*[ \t]*(.*)$", text.replace("’", "'"), re.M)
        if not m or words(m.group(1)) < 1:
            problems.append(f"{name}: '{label}:' is missing or empty in the Summary.")
    return problems


def gap_codes(path: Path) -> list[str]:
    text = read(path) or ""
    gaps = md.find(md.sections(text), "gaps")
    out = []
    for r in md.table(gaps) if gaps else []:
        col = next((h for h in r if "gap code" in h or h == "code"), None)
        if col:
            out += [c for c in GAP_CODE.findall(r[col]) if c in GAP_CODES]
    return out


def filled_sections(path: Path, template_name: str, headings: list[str], min_words: int = 5) -> list[str]:
    """Each named section exists and has at least min_words of the author's own words."""
    name = rel(path)
    text = read(path)
    if text is None:
        return [f"{name} doesn't exist yet."]
    secs = md.sections(text)
    tsecs = md.sections(template(template_name)) if template_name else []
    problems = []
    for h in headings:
        s = md.find(secs, h)
        t = md.find(tsecs, h)
        if s is None:
            problems.append(f"{name}: section '{h}' is missing.")
        elif words(" ".join(md.own_words(s, t.text if t else ""))) < min_words:
            problems.append(f"{name}: section '{h}' is empty or too short to say anything.")
    return problems


def table_rows(path: Path, heading: str, required: list[str], min_rows: int) -> tuple[list[dict], list[str]]:
    """Rows of the first table under heading whose required columns are all filled."""
    name = rel(path)
    text = read(path)
    if text is None:
        return [], [f"{name} doesn't exist yet."]
    s = md.find(md.sections(text), heading) if heading else md.Section(1, "", text.splitlines())
    rows = md.table(s) if s else []
    if not rows:
        return [], [f"{name}: no table found under '{heading}'."]
    cols = {}
    for req in required:
        col = next((h for h in rows[0] if md.norm(req) in h), None)
        if col is None:
            return [], [f"{name}: the table under '{heading}' needs a '{req}' column."]
        cols[req] = col
    good = [r for r in rows if all(md.filled(r[c]) for c in cols.values())]
    if len(good) < min_rows:
        return good, [f"{name}: {len(good)} complete row(s) in the '{heading}' table (every one of {', '.join(required)} filled); expected at least {min_rows}."]
    return good, []


def word_limit(path: Path, limit: int, skip_headings: bool = True) -> list[str]:
    text = read(path)
    if text is None:
        return [f"{rel(path)} doesn't exist yet."]
    body = md.strip_comments(text)
    if skip_headings:
        body = "\n".join(l for l in body.splitlines() if not l.startswith("#"))
    n = words(body)
    if n == 0:
        return [f"{rel(path)} is empty."]
    if n > limit:
        return [f"{rel(path)} is {n} words; the limit is {limit}."]
    return []
