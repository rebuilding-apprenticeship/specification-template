"""SPC-12 ★ · Gate: design note and spec for your service. Generic: it reads SPC-12/gate.toml and
drives your service's repository through git and your own test command. It never imports your code."""

from __future__ import annotations


from harness import acceptance as acc
from harness import common as c
from harness import design, docs, layout, metrics

EX = "SPC-12"


def _gate():
    try:
        cfg = layout.gate_config()
    except LookupError as e:
        c.fail(str(e))
    if not cfg:
        c.fail("SPC-12/gate.toml doesn't exist. python run.py start SPC-12 creates it; fill in where your service is.")
    missing = [k for k in ("repo", "base", "acceptance", "implementation", "test_command") if not cfg.get(k) or "<" in str(cfg.get(k))]
    if missing:
        c.fail(f"SPC-12/gate.toml: fill in {', '.join(missing)} (see the comments in the file).")
    repo = layout.gate_repo()
    if not repo or not repo.is_dir():
        c.fail(f"SPC-12/gate.toml: repo = {cfg['repo']!r} isn't a folder on this machine.")
    if not acc.is_repo(repo):
        c.fail(f"{repo} isn't a git repository with commits.")
    try:
        acc.git(repo, "rev-parse", "--verify", f"{cfg['base']}^{{commit}}")
    except RuntimeError:
        c.fail(f"SPC-12/gate.toml: base = {cfg['base']!r} isn't a commit in {repo}.")
    return cfg, repo


def test_gate_config():
    _gate()


def test_design_note():
    c.problems(design.note_problems(layout.REPO / "SPC-12/design-note.md", min_options=2, words=1500))


def test_spec_with_checkable_constraints():
    cfg, repo = _gate()
    c.spec("SPC-12/spec.md", constraint_checks=True)


def test_acceptance_tests_fail_at_base():
    cfg, repo = _gate()
    r = metrics.run_on_starter(EX, repo, list(cfg["acceptance"]))
    if r.ok:
        c.fail(f"Your acceptance tests pass at base {cfg['base']} ({r.summary}), before the feature exists.\n"
               "Expected: they fail there. Check that test_command runs the feature's tests and that base is the commit before the feature.")


def test_acceptance_tests_pass_now():
    cfg, repo = _gate()
    r = metrics.run_acceptance(EX, repo)
    if not r.ok:
        c.fail(f"`{cfg['test_command']}` fails in {repo} ({r.summary}).\nExpected: exit code 0 once the feature is done.\n\n{r.output[-2500:]}")


def test_tests_committed_first():
    cfg, repo = _gate()
    c.tests_first(EX, repo)


def test_verification_report():
    _, found = docs.table_rows(layout.REPO / "SPC-12/verification-report.md", "What I checked", ["check", "how", "result", "evidence"], 1)
    found += docs.filled_sections(layout.REPO / "SPC-12/verification-report.md", "verification-report.md", ["My breaking case"], 20)
    c.problems(found)


def test_retrospective_and_observation():
    c.retro("SPC-12/retro.md")
    c.doc("SPC-12/observation.md", "observation.md", ["Metrics", "Alerts and incidents", "What the observation told me"])


def test_agent_runs_recorded():
    c.transcripts(EX, 1)


def test_metrics_recorded():
    c.transcripts(EX, 1)
    data = c.metrics_recorded(EX)
    # The run budget (8) is recorded in metrics.json and discussed in review, never enforced here.
    assert data.get("run_budget") == 8
