"""Spec-quality evidence for one exercise, written to <exercise>/metrics.json.

What is measured (curriculum §5, as far as the pilot can without a platform):
  sessions          per agent run (transcript <EX>-rN): model requests, prompts you typed, tool
                    calls, tokens, cost, errors, models, start and end
  acceptance        your acceptance tests: fail on the starter? pass now? committed first?
  runs_to_green     how many runs had started when a commit first made your acceptance tests pass
                    (each implementation commit after the tests is checked out and run)
  spec_revisions    commits that changed a spec file in this exercise
  gap_codes         gap codes counted across this exercise's retrospectives
  changed_files     implementation files that differ from the starter, with lines changed: the
                    reviewer reads it against the spec's scope ("unrequested change size")
None of these is a grade. The reviewer sees all of them next to your documents.
"""

from __future__ import annotations

import difflib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from harness import acceptance as acc
from harness import docs, layout
from harness.transcripts import exercise_sessions

MAX_HISTORY_RUNS = 15


def starter_dir(code: str) -> Path | None:
    target = layout.target_of(code)
    if not target:
        return None
    return layout.TARGETS / target / layout.variant_of(code)


def workdirs(code: str) -> list[Path]:
    """The code folders that carry your acceptance tests."""
    ex = layout.get(code)
    if code == "SPC-10":
        runs = ex.dir / "runs"
        return sorted((p for p in runs.glob("r*") if p.is_dir()), key=lambda p: int(p.name[1:]) if p.name[1:].isdigit() else 0)
    if code == "SPC-12":
        r = layout.gate_repo()
        return [r] if r else []
    w = ex.work()
    return [w] if w else []


def acceptance_dirs(code: str) -> list[str]:
    if code == "SPC-12":
        return list(layout.gate_config().get("acceptance") or [])
    return ["acceptance"]


def run_acceptance(code: str, workdir: Path) -> acc.RunResult:
    if code == "SPC-12":
        return acc.run_command(workdir, str(layout.gate_config().get("test_command", "false")))
    if code == "SPC-10":
        # SPC-10 keeps one copy of the tests (SPC-10/acceptance) and runs it against every run folder
        with acc.tempdir() as tmp:
            tree = acc.overlay(workdir, layout.get(code).dir, ["acceptance"], Path(tmp) / "t")
            return acc.run_tests(tree, layout.variant_of(code), ["acceptance"])
    return acc.run_tests(workdir, layout.variant_of(code), ["acceptance"])


def run_on_starter(code: str, workdir: Path, folders: list[str]) -> acc.RunResult:
    """Today's test folders, on the code you started from."""
    with acc.tempdir() as tmp:
        if code == "SPC-12":
            cfg = layout.gate_config()
            base = acc.materialise(workdir, str(cfg["base"]), "", Path(tmp) / "base")
            for d in folders:
                if (base / d).exists():
                    shutil.rmtree(base / d)
                if (workdir / d).exists():
                    shutil.copytree(workdir / d, base / d, ignore=acc.IGNORE)
            return acc.run_command(base, str(cfg.get("test_command", "false")))
        source = layout.get(code).dir if code == "SPC-10" else workdir
        tree = acc.overlay(starter_dir(code), source, folders, Path(tmp) / "starter")
        return acc.run_tests(tree, layout.variant_of(code), folders)


def git_root_and_path(code: str, workdir: Path) -> tuple[Path, str]:
    if code == "SPC-12":
        return workdir, ""
    return layout.REPO, str(workdir.relative_to(layout.REPO))


def test_order(code: str, workdir: Path) -> acc.Order:
    root, path = git_root_and_path(code, workdir)
    if code == "SPC-12":
        cfg = layout.gate_config()
        dirs = list(cfg.get("acceptance") or [])
        return acc.order(root, "", dirs[0] if dirs else "acceptance", dirs[1:], list(cfg.get("implementation") or []) or None,
                         base_sha=str(cfg.get("base")))
    other = ["tests"] + (["characterisation"] if code == "SPC-06" else [])
    return acc.order(root, path, "acceptance", other, by_part=(code == "SPC-05"))


def first_green(code: str, workdir: Path, order: acc.Order) -> acc.Commit | None:
    """The first implementation commit after the tests at which the acceptance tests pass."""
    root, path = git_root_and_path(code, workdir)
    after = min((c.time for c in order.tests.values()), default=0)
    for c in [c for c in order.impl if c.time >= after][:MAX_HISTORY_RUNS]:
        with acc.tempdir() as tmp:
            tree = acc.materialise(root, c.sha, path, Path(tmp))
            if code == "SPC-12":
                r = acc.run_command(tree, str(layout.gate_config().get("test_command", "false")))
            else:
                r = acc.run_tests(tree, layout.variant_of(code), ["acceptance"])
            if r.ok:
                return c
    return None


def runs_to_green(sessions: list[dict], green: acc.Commit | None) -> tuple[int | None, str]:
    if green is None:
        return None, "no commit has made the acceptance tests pass yet"
    if not sessions:
        return None, "no agent transcripts, so runs can't be counted"
    t = datetime.fromtimestamp(green.time, timezone.utc)
    started = [s for s in sessions if s["start"] and datetime.fromisoformat(s["start"]) <= t]
    if not started:
        return None, f"the first green commit {green.short} predates every agent run"
    note = f"first green commit {green.short} at {t.isoformat()}"
    last_end = max(datetime.fromisoformat(s["end"]) for s in started)
    if (t - last_end).total_seconds() > 15 * 60:
        note += "; it came more than 15 minutes after the last run before it ended, so hand edits may be included (read the history)"
    return len(started), note


def changed_files(code: str, workdir: Path) -> list[dict]:
    starter = starter_dir(code)
    if starter is None or not workdir.exists():
        return []
    skip = {"acceptance", "characterisation", "node_modules", "__pycache__", ".pytest_cache"}
    out = []
    names = set()
    for base in (starter, workdir):
        for p in base.rglob("*"):
            if p.is_file() and not (set(p.relative_to(base).parts) & skip) and p.name != ".starter" and p.suffix not in (".pyc",):
                names.add(str(p.relative_to(base)))
    for name in sorted(names):
        a, b = starter / name, workdir / name
        old = a.read_text(encoding="utf-8", errors="replace").splitlines() if a.exists() else []
        new = b.read_text(encoding="utf-8", errors="replace").splitlines() if b.exists() else []
        if old == new:
            continue
        added = removed = 0
        for line in difflib.unified_diff(old, new, lineterm="", n=0):
            if line.startswith("+") and not line.startswith("+++"):
                added += 1
            elif line.startswith("-") and not line.startswith("---"):
                removed += 1
        out.append({"file": name, "added": added, "removed": removed,
                    "status": "new" if not a.exists() else "deleted" if not b.exists() else "changed"})
    return out


def spec_revisions(code: str) -> int:
    ex = layout.get(code)
    if not acc.is_repo(layout.REPO):
        return 0
    count = 0
    for c in acc.history(layout.REPO, code):
        if any(Path(f).name.startswith("spec") and f.endswith(".md") or "/parts/" in f for f in c.files):
            count += 1
    return count


def compute(code: str, *, history: bool = True) -> dict:
    ex = layout.get(code)
    sessions = [s.as_dict() for s in exercise_sessions(ex.dir / "transcripts", code)]
    live = sorted(p.stem for p in (layout.REPO / "transcripts").glob(f"{code}-r*.jsonl")) if (layout.REPO / "transcripts").is_dir() else []
    exported = {s["session"] for s in sessions}
    result: dict = {
        "exercise": code,
        "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sessions": sessions,
        "not_exported": [s for s in live if s not in exported],
        "totals": {k: sum(s[k] for s in sessions) for k in ("agent_requests", "prompts", "tool_calls", "input_tokens", "output_tokens", "errors")}
        | {"cost_usd": round(sum(s["cost_usd"] for s in sessions), 4), "runs": len(sessions)},
        "run_budget": ex.run_budget,
        "spec_revisions": spec_revisions(code),
        "gap_codes": {},
    }
    for retro in sorted(ex.dir.glob("retro*.md")):
        for c in docs.gap_codes(retro):
            result["gap_codes"][c] = result["gap_codes"].get(c, 0) + 1
    if ex.acceptance:
        result["acceptance"] = []
        try:
            dirs = workdirs(code)
        except LookupError as e:
            dirs, result["acceptance_error"] = [], str(e)
        for w in dirs:
            entry: dict = {"workdir": docs.rel(w)}
            try:
                head = run_acceptance(code, w)
                entry["now"] = {"passed": head.ok, "summary": head.summary}
                start = run_on_starter(code, w, acceptance_dirs(code))
                entry["starter"] = {"failed": not start.ok, "summary": start.summary}
                if code != "SPC-10" and acc.is_repo(git_root_and_path(code, w)[0]):
                    o = test_order(code, w)
                    entry["order"] = {"tests_commits": {g: c.short for g, c in o.tests.items()},
                                      "implementation_commits": len(o.impl), "problems": o.problems,
                                      "test_edits_after_implementation": o.test_edits_after_impl}
                    if history:
                        g = first_green(code, w, o)
                        n, note = runs_to_green(sessions, g)
                        entry["runs_to_green"], entry["runs_to_green_note"] = n, note
                        result["runs_to_green"] = n
                entry["changed_files"] = changed_files(code, w) if code != "SPC-12" else []
            except Exception as e:  # noqa: BLE001 - metrics must never crash the caller
                entry["error"] = f"{type(e).__name__}: {e}"
            result["acceptance"].append(entry)
    return result


def write(code: str, **kw) -> tuple[Path, dict]:
    data = compute(code, **kw)
    path = layout.get(code).dir / "metrics.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path, data


def describe(data: dict) -> str:
    lines = [f"{data['exercise']} metrics"]
    if not data["sessions"]:
        lines.append("  agent runs: none exported yet (python run.py transcripts … after a run)")
    for s in data["sessions"]:
        models = ", ".join(s["models"]) or "?"
        lines.append(f"  {s['session']}: {s['agent_requests']} model requests, {s['prompts']} prompts typed, {s['tool_calls']} tool calls, "
                     f"{s['input_tokens'] + s['cache_read_tokens'] + s['cache_write_tokens']:,} input / {s['output_tokens']:,} output tokens, ${s['cost_usd']:.2f}, {models}")
    if data["not_exported"]:
        lines.append(f"  recorded but not exported: {', '.join(data['not_exported'])} (python run.py transcripts {data['exercise']})")
    t = data["totals"]
    budget = f" of a budget of {data['run_budget']}" if data.get("run_budget") else ""
    lines.append(f"  total: {t['runs']} run(s){budget}, {t['agent_requests']} model requests, {t['prompts']} prompts, ${t['cost_usd']:.2f}")
    for a in data.get("acceptance", []):
        if "error" in a:
            lines.append(f"  acceptance ({a['workdir']}): couldn't evaluate: {a['error']}")
            continue
        lines.append(f"  acceptance ({a['workdir']}): now {'PASS' if a['now']['passed'] else 'FAIL'} ({a['now']['summary']}); "
                     f"on the starter {'fail, as it should' if a['starter']['failed'] else 'PASS (they should fail there)'} ({a['starter']['summary']})")
        if "order" in a:
            o = a["order"]
            lines.append(f"    tests first: {'yes' if not o['problems'] else 'no: ' + o['problems'][0]}")
            if o["test_edits_after_implementation"]:
                lines.append(f"    acceptance tests changed in {o['test_edits_after_implementation']} commit(s) after the implementation started")
        if "runs_to_green" in a:
            lines.append(f"    runs to green: {a['runs_to_green'] if a['runs_to_green'] is not None else 'not derivable'} ({a['runs_to_green_note']})")
        if a.get("changed_files"):
            total = sum(f["added"] + f["removed"] for f in a["changed_files"])
            lines.append(f"    changed vs starter: {len(a['changed_files'])} file(s), {total} lines: "
                         + ", ".join(f"{f['file']} +{f['added']}/-{f['removed']}" for f in a["changed_files"][:6]))
    if data["spec_revisions"]:
        lines.append(f"  spec revisions (commits): {data['spec_revisions']}")
    if data["gap_codes"]:
        lines.append("  gap codes: " + ", ".join(f"{k} {v}" for k, v in sorted(data["gap_codes"].items(), key=lambda kv: -kv[1])))
    return "\n".join(lines)
