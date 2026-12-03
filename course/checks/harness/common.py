"""Checks shared by several exercises. Each fails with expected / found / where to look."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from harness import acceptance as acc
from harness import docs, layout, metrics
from harness.transcripts import exercise_sessions


def fail(message: str) -> None:
    pytest.fail(message, pytrace=False)


def problems(found: list[str]) -> None:
    if found:
        fail("\n".join(found))


def started(code: str) -> str:
    try:
        return layout.variant_of(code)
    except LookupError as e:
        fail(str(e))


def workdir(code: str) -> Path:
    started(code)
    w = layout.get(code).work()
    if w is None or not w.exists():
        fail(f"{code}'s codebase folder ({docs.rel(w) if w else '?'}) is missing. python run.py start {code} creates it.")
    return w


def _tail(text: str, n: int = 2500) -> str:
    return text[-n:].strip()


def acceptance_pass_now(code: str, w: Path | None = None) -> acc.RunResult:
    w = w or workdir(code)
    r = metrics.run_acceptance(code, w)
    if not r.collected:
        fail(f"No acceptance tests in {docs.rel(w)}/acceptance/.\nExpected: your test files there "
             f"({'test_*.py' if layout.variant_of(code) == 'py' else '*.test.ts'}), written before the agent runs. See course/briefs/{code}.md.")
    if not r.ok:
        fail(f"Your acceptance tests fail on your current code ({r.summary}).\nExpected: they pass once the feature is done. "
             f"Run them yourself with python run.py test {code} acceptance.\n\n{_tail(r.output)}")
    return r


def acceptance_fail_on_starter(code: str, w: Path | None = None, folders: list[str] | None = None) -> None:
    w = w or workdir(code)
    r = metrics.run_on_starter(code, w, folders or ["acceptance"])
    if not r.collected:
        fail(f"No acceptance tests found in {docs.rel(w)}/acceptance/.")
    if r.ok:
        fail(f"Your acceptance tests pass on the starter codebase ({r.summary}), before any feature exists.\n"
             "Expected: at least one fails there, because the feature doesn't exist yet. A test that passes either way "
             "can't tell you whether the agent built the feature.\nLook for assertions on behaviour the starter already has, "
             "or tests that catch every error and pass.")


def characterisation_pass_on_starter(code: str, w: Path) -> None:
    r = metrics.run_on_starter(code, w, ["characterisation"])
    if not r.collected:
        fail(f"No characterisation tests in {docs.rel(w)}/characterisation/. See course/briefs/{code}.md, step 2.")
    if not r.ok:
        fail(f"Your characterisation tests fail on the starter codebase ({r.summary}).\nExpected: they pass there, because they "
             "describe what the code does today, not what you think it should do.\n\n" + _tail(r.output))


def characterisation_pass_now(code: str, w: Path) -> None:
    r = acc.run_tests(w, layout.variant_of(code), ["characterisation"])
    if r.collected and not r.ok:
        fail(f"Your characterisation tests fail on the changed code ({r.summary}).\nExpected: the change keeps every behaviour "
             "they lock. Either the agent changed something it shouldn't have, or your spec allowed it.\n\n" + _tail(r.output))


def own_tests_still_pass(code: str, w: Path | None = None) -> None:
    """The codebase's own tests, as shipped, against your code: existing behaviour is intact."""
    w = w or workdir(code)
    starter = metrics.starter_dir(code)
    with acc.tempdir() as tmp:
        tree = acc.overlay(w, starter, ["tests"], Path(tmp) / "t")
        r = acc.run_tests(tree, layout.variant_of(code), ["tests"])
    if not r.ok:
        fail(f"The codebase's own tests (as shipped) fail on your code ({r.summary}).\nExpected: they still pass, because the "
             "feature shouldn't change existing behaviour. If your spec changes it on purpose, say so in the pull request.\n\n"
             + _tail(r.output))


def tests_first(code: str, w: Path | None = None) -> None:
    w = w or workdir(code)
    root, _ = metrics.git_root_and_path(code, w)
    if not acc.is_repo(root):
        fail(f"{docs.rel(root)} isn't a git repository with commits, so the order of tests and implementation can't be read.\n"
             "Commit your acceptance tests on their own, then the agent's output.")
    o = metrics.test_order(code, w)
    if o.problems:
        fail("Tests first: " + "\n".join(o.problems) +
             "\nExpected history: starter, then a commit with only your acceptance tests (and docs), then the agent's implementation.")


def transcripts(code: str, min_runs: int) -> list:
    ex = layout.get(code)
    folder = ex.dir / "transcripts"
    sessions = exercise_sessions(folder, code)
    live = list((layout.REPO / "transcripts").glob(f"{code}-r*.jsonl")) if (layout.REPO / "transcripts").is_dir() else []
    if len(sessions) < min_runs:
        hint = (f"\n{len(live)} recorded session(s) for {code} are waiting in transcripts/: run python run.py transcripts {code}." if live
                else f"\nEach run starts with python run.py agent {code}, which names the session {code}-r1, {code}-r2, …")
        fail(f"Found {len(sessions)} exported agent run(s) in {code}/transcripts/; this exercise expects at least {min_runs}.{hint}")
    problems_ = []
    for s in sessions:
        if s.malformed_lines:
            problems_.append(f"{s.file}: {s.malformed_lines} line(s) aren't resillm transcript entries. Export again; don't edit transcripts.")
        if s.agent_requests == 0:
            problems_.append(f"{s.file}: no model requests recorded. Did the agent talk to resillm (ANTHROPIC_BASE_URL)?")
        if not (folder / f"{s.session}.md").exists():
            problems_.append(f"{code}/transcripts/{s.session}.md is missing (the readable export). python run.py transcripts {code} writes it; it needs resillm installed.")
    problems(problems_)
    return sessions


def metrics_recorded(code: str) -> dict:
    path = layout.get(code).dir / "metrics.json"
    if not path.exists():
        fail(f"{code}/metrics.json doesn't exist yet. Run python run.py spec-metrics {code} (python run.py submit runs it too).")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        fail(f"{code}/metrics.json isn't valid JSON. Regenerate it: python run.py spec-metrics {code}.")
    have = {s.session for s in exercise_sessions(layout.get(code).dir / "transcripts", code)}
    recorded = {s["session"] for s in data.get("sessions", [])}
    if have != recorded:
        fail(f"{code}/metrics.json is out of date: it covers runs {sorted(recorded) or 'none'}, the transcripts folder has "
             f"{sorted(have) or 'none'}. Run python run.py spec-metrics {code}.")
    return data


def doc(path: str, template: str, headings: list[str], min_words: int = 5) -> None:
    problems(docs.filled_sections(layout.REPO / path, template, headings, min_words))


def spec(path: str, **kw) -> None:
    problems(docs.spec_problems(layout.REPO / path, **kw))


def retro(path: str, **kw) -> None:
    problems(docs.retro_problems(layout.REPO / path, **kw))


def first_commit_index(path: str) -> int | None:
    """Position (in HEAD's history, oldest first) of the first commit in which path has content of
    its own: a stub committed unchanged from its template doesn't count."""
    if not acc.is_repo(layout.REPO):
        return None
    stub = next((t for ex in layout.EXERCISES.values() for d, t in ex.stubs.items() if d == path), None)
    template = (layout.REPO / stub).read_text(encoding="utf-8") if stub else None
    order = acc.git(layout.REPO, "rev-list", "--reverse", "HEAD").split()
    for sha in acc.git(layout.REPO, "log", "--reverse", "--format=%H", "--", path).split():
        try:
            content = acc.git(layout.REPO, "show", f"{sha}:{path}")
        except RuntimeError:
            continue
        if template is None or content.strip() != template.strip():
            return order.index(sha)
    return None


def committed_before(first: str, second: str, why: str) -> None:
    a, b = first_commit_index(first), first_commit_index(second)
    if a is None:
        fail(f"{first} isn't committed yet. {why}")
    if b is not None and a >= b:
        fail(f"{first} was first committed {'in the same commit as' if a == b else 'after'} {second}. {why}")
