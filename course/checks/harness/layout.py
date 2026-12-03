"""Where each exercise keeps its files, its code and its agent runs.

One table for everything: `python run.py start` reads it to create folders, `python run.py agent` to know where the
agent works, `python run.py spec-metrics` and the checks to find acceptance tests and transcripts.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
COURSE = REPO / "course"  # the programme's part: briefs, checks, tools, codebases and document templates
TARGETS = COURSE / "targets"


@dataclass(frozen=True)
class Exercise:
    code: str
    title: str
    target: str | None = None          # 'tally' or 'dispatch': the codebase copied into the exercise
    workdir: str | None = None         # the copy, relative to the exercise folder
    acceptance: bool = False           # learner's acceptance tests in <workdir>/acceptance, tests-first
    characterisation: bool = False     # SPC-06: <workdir>/characterisation pass before and after
    agent: bool = True                 # agent runs are part of the exercise
    min_runs: int = 0                  # transcripts the checks expect (sessions <code>-r1, -r2, …)
    run_budget: int | None = None      # recorded and compared, never enforced
    stubs: dict[str, str] = field(default_factory=dict)  # deliverable -> template it starts from (both relative to REPO)

    @property
    def dir(self) -> Path:
        return REPO / self.code

    @property
    def slug(self) -> str:
        return self.code.lower().replace("-", "")

    def work(self, run: int | None = None) -> Path | None:
        """The folder the agent works in for a run."""
        if self.code == "SPC-01" and run == 1:
            return self.dir / "run1"
        if self.code == "SPC-10" and run is not None:
            return self.dir / "runs" / f"r{run}"
        if self.code == "SPC-12":
            return gate_repo()
        return self.dir / self.workdir if self.workdir else None


SPEC = "course/templates/spec.md"
RETRO = "course/templates/retrospective.md"

EXERCISES: dict[str, Exercise] = {e.code: e for e in [
    Exercise("SPC-01", "Rewrite the ticket", "tally", "tally", acceptance=True, min_runs=2, stubs={
        "SPC-01/run1-retro.md": RETRO, "SPC-01/ticket1-spec.md": SPEC, "SPC-01/ticket2-spec.md": "course/templates/spec-with-questions.md",
        "SPC-01/ticket3-spec.md": "course/templates/spec-with-questions.md", "SPC-01/reflection.md": "course/templates/reflection.md"}),
    Exercise("SPC-02", "First spec, first diff against intent", "tally", "tally", acceptance=True, min_runs=2, stubs={
        "SPC-02/intent-note.md": "course/templates/intent-note.md", "SPC-02/spec-v1.md": SPEC,
        "SPC-02/diff-annotations.md": "course/templates/diff-annotations.md", "SPC-02/retro-run1.md": RETRO}),
    Exercise("SPC-03", "Constraints with numbers", "tally", "tally", acceptance=True, min_runs=1, stubs={
        "SPC-03/spec.md": SPEC, "SPC-03/constraint-verification.md": "course/templates/constraint-verification.md", "SPC-03/retro.md": RETRO}),
    Exercise("SPC-04", "Acceptance criteria first, as tests", "tally", "tally", acceptance=True, min_runs=1, stubs={
        "SPC-04/spec.md": SPEC, "SPC-04/retro.md": "course/templates/retrospective-tests.md"}),
    Exercise("SPC-05", "Decompose for several agent runs", "tally", "tally", acceptance=True, min_runs=3, stubs={
        "SPC-05/plan.md": "course/templates/decomposition-plan.md", "SPC-05/parts/part-1.md": SPEC,
        "SPC-05/merge-log.md": "course/templates/merge-log.md", "SPC-05/retro.md": "course/templates/retrospective-seams.md"}),
    Exercise("SPC-06", "Specifying a change to legacy code", "dispatch", "dispatch", acceptance=True, characterisation=True, min_runs=1, stubs={
        "SPC-06/behaviour-note.md": "course/templates/behaviour-note.md", "SPC-06/spec.md": SPEC, "SPC-06/retro.md": RETRO,
        "SPC-06/refactor-later.md": "course/templates/refactor-later.md"}),
    Exercise("SPC-07", "Design note with trade-offs", "dispatch", "dispatch", min_runs=1, stubs={
        "SPC-07/design-note.md": "course/templates/design-note.md", "SPC-07/spec.md": SPEC}),
    Exercise("SPC-08", "Specifying under ambiguity", "tally", "tally", acceptance=True, min_runs=2, stubs={
        "SPC-08/questions.md": "course/templates/questions.md", "SPC-08/stakeholder-chat.md": "course/templates/stakeholder-chat.md",
        "SPC-08/spec-v1.md": SPEC, "SPC-08/retro.md": "course/templates/retrospective-questions.md"}),
    Exercise("SPC-09", "Reviewing someone else's spec", "tally", "tally", min_runs=1, stubs={
        "SPC-09/review-seeded.md": "course/templates/spec-review.md", "SPC-09/review-peer.md": "course/templates/spec-review.md"}),
    Exercise("SPC-10", "Same spec, three runs", "tally", None, acceptance=True, min_runs=7, stubs={
        "SPC-10/differences.md": "course/templates/differences.md", "SPC-10/reflection.md": "course/templates/reflection.md"}),
    Exercise("SPC-11", "Measuring your own specs", agent=False, stubs={
        "SPC-11/analysis.md": "course/templates/spec-analysis.md", "SPC-11/checklist.md": "course/templates/personal-checklist.md"}),
    Exercise("SPC-12", "Gate: design note and spec for your service", None, None, acceptance=True, min_runs=1, run_budget=8, stubs={
        "SPC-12/gate.toml": "course/templates/gate.toml", "SPC-12/design-note.md": "course/templates/design-note.md", "SPC-12/spec.md": SPEC,
        "SPC-12/verification-report.md": "course/templates/verification-report.md", "SPC-12/retro.md": RETRO,
        "SPC-12/observation.md": "course/templates/observation.md"}),
]}


def get(code: str) -> Exercise:
    ex = EXERCISES.get(code.upper())
    if ex is None:
        raise LookupError(f"No exercise called {code}. The codes are SPC-01 to SPC-12.")
    return ex


def variant_of(code: str) -> str:
    path = REPO / code / "VARIANT"
    if not path.exists():
        raise LookupError(
            f"{code} hasn't been started, so nothing knows which language you chose.\n"
            f"Expected: a file {code}/VARIANT containing py or ts.\n"
            f"Fix: run  python run.py start {code} --variant py  (or VARIANT=ts)."
        )
    value = path.read_text(encoding="utf-8").strip()
    if value not in ("py", "ts"):
        raise LookupError(f"{code}/VARIANT says '{value}'. It should say py or ts. Run python run.py start {code} --variant py (or ts).")
    return value


def target_of(code: str) -> str | None:
    """SPC-10 lets you choose: your SPC-04 spec (tally) or your SPC-06 spec (dispatch)."""
    ex = get(code)
    path = REPO / code / "TARGET"
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    return ex.target


def gate_repo() -> Path | None:
    """SPC-12 works in your own service's repository, named in SPC-12/gate.toml."""
    cfg = gate_config()
    repo = cfg.get("repo")
    if not repo or "<" in str(repo):
        return None
    p = Path(os.path.expanduser(str(repo)))
    return p if p.is_absolute() else (REPO / p).resolve()


def gate_config() -> dict:
    import tomllib

    path = REPO / "SPC-12" / "gate.toml"
    if not path.exists():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise LookupError(f"SPC-12/gate.toml isn't valid TOML: {e}") from e


def words(text: str) -> int:
    return len([w for w in text.replace("…", " ").split() if any(c.isalnum() for c in w)])
