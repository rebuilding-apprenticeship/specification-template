"""Specification (SPC): every command for this repository. Run `python run.py` to see them.

Works the same on macOS, Linux and Windows. Needs Python 3.11+ to start; the checks' own tools
are installed by uv (`python run.py setup`). Most commands are carried out by course/tools/spc.py.
"""

from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
COURSE = REPO / "course"  # the programme's briefs, checks, tools, codebases and document templates
TRACK = "SPC"

HELP = """Usage: python run.py <command>

  setup                               install everything (needs uv; Node 22+ for TypeScript)
  doctor                              check that everything this track needs is installed
  update                              bring the programme's files up to date (never touches your work)
  start SPC-04 --variant py|ts        start an exercise: branch, a copy of the codebase, document stubs
  agent [SPC-04] [--run n] [--model …]   start resillm if needed and print the command that launches your agent
  agent-stop                          stop resillm
  transcripts [SPC-04]                copy the exercise's recorded runs into SPC-04/transcripts/ (md + jsonl)
  spec-metrics [SPC-04]               runs, prompts, tokens, runs-to-green, tests first? -> SPC-04/metrics.json
  test [SPC-04] [--run n] [acceptance]   run the codebase's tests and your acceptance tests
  tally [SPC-04]                      serve the exercise's copy of tally on http://127.0.0.1:8080
  spec-diff                           SPC-10: your acceptance tests against every run
  spec-dashboard                      SPC-11: all your metrics and gap codes in SPC-11/dashboard.md
  check [SPC-04]                      run an exercise's checks (default: the exercise of the current branch)
  check-all                           run the checks of every exercise you've started
  hooks                               run the current exercise's checks before each commit
  submit [SPC-04]                     export transcripts, record metrics, commit, push, print the review PR link"""


def say(msg: str) -> None:
    print(msg, flush=True)


def fail(msg: str) -> int:
    print(msg, file=sys.stderr)
    return 1


def uv() -> str:
    found = shutil.which("uv")
    if not found:
        sys.exit("uv is not installed. Install it: https://docs.astral.sh/uv/getting-started/installation/\n"
                 "Then run: python run.py setup")
    return found


def call(cmd: list[str], cwd: Path = REPO, env: dict | None = None) -> int:
    return subprocess.call(cmd, cwd=cwd, env={**os.environ, **(env or {})})


def in_checks(*args: str, cwd: Path = REPO) -> int:
    """Run a command with the checks' Python environment."""
    return call([uv(), "run", "--project", str(COURSE / "checks"), "--quiet", *args], cwd=cwd)


def git(*args: str, check: bool = True) -> str:
    res = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    if check and res.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{res.stderr.strip()}")
    return res.stdout.strip()


def code(arg: str) -> str | None:
    m = re.fullmatch(rf"(?:{TRACK}-?)?(\d{{1,2}})", arg.strip(), re.I)
    return f"{TRACK}-{int(m.group(1)):02d}" if m else None


def exercise(args: list[str]) -> tuple[str, list[str]]:
    """The exercise named first in args (RDG-01, rdg-01, 01 or 1), or the current branch's; and the rest of args."""
    if args and code(args[0]):
        ex, rest = code(args[0]), args[1:]
    else:
        branch = git("rev-parse", "--abbrev-ref", "HEAD", check=False)
        if not re.fullmatch(rf"{TRACK.lower()}-\d\d", branch):
            sys.exit(f"Say which exercise, e.g. python run.py check {TRACK}-01 (you're on branch '{branch}').")
        ex, rest = branch.upper(), args
    if not (COURSE / "briefs" / f"{ex}.md").exists():
        sys.exit(f"No exercise called {ex}. See course/briefs/.")
    return ex, rest


def started() -> list[str]:
    path = REPO / ".exercises"
    return [l.strip() for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def checks_dir(ex: str) -> Path:
    return COURSE / "checks" / ex.lower().replace("-", "")


def spc(*args: str) -> int:
    return in_checks("python", "course/tools/spc.py", *args)


# Commands ------------------------------------------------------------------------------------


def cmd_setup(args: list[str]) -> int:
    if call([uv(), "sync", "--project", "course/checks", "--quiet"]) != 0:
        return fail("Installing the checks' tools failed. Run `python run.py doctor` to see what's missing.")
    say("Ready. Run `python run.py doctor` to check Node and resillm, then: python run.py start SPC-01 --variant py   (or --variant ts)")
    return 0


def cmd_start(args: list[str]) -> int:
    if not args or not code(args[0]):
        return fail("Say which exercise: python run.py start SPC-01 --variant py")
    ex, rest = exercise(args)
    if git("rev-parse", "--git-dir", check=False):
        branch = ex.lower()
        if git("rev-parse", "--abbrev-ref", "HEAD") != branch:
            exists = subprocess.run(["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"], cwd=REPO).returncode == 0
            git("switch", "--quiet", *([] if exists else ["-c"]), branch)
        say(f"On branch {branch}.")
    else:
        say("Not a git repository: the checks need your commit history (tests before implementation). Run git init first.")
    return spc("start", ex, *rest)


def with_exercise(sub: str):
    def run(args: list[str]) -> int:
        ex, rest = exercise(args)
        return spc(sub, ex, *rest)
    return run


def cmd_check(args: list[str]) -> int:
    ex, rest = exercise(args)
    if not checks_dir(ex).is_dir():
        return fail(f"No checks for {ex} yet.")
    return in_checks("pytest", str(checks_dir(ex).relative_to(REPO)), *rest)


def cmd_check_all(args: list[str]) -> int:
    if not started():
        return fail(f"No exercises started yet. Run: python run.py start {TRACK}-01 --variant py")
    status = 0
    for ex in started():
        say(f"== {ex}")
        status |= cmd_check([ex]) != 0
    return status


def cmd_check_ci(args: list[str]) -> int:
    return in_checks("python", "course/checks/harness/ci.py")


def cmd_hooks(args: list[str]) -> int:
    git("config", "core.hooksPath", ".githooks")
    say("Installed: each commit on an exercise branch runs that exercise's checks. Skip once with git commit --no-verify.")
    return 0


def cmd_submit(args: list[str]) -> int:
    ex, _ = exercise(args)
    branch = ex.lower()
    current = git("rev-parse", "--abbrev-ref", "HEAD")
    if current != branch:
        return fail(f"You're on '{current}'. Submit from the exercise branch: git switch {branch}")
    spc("transcripts", ex)
    spc("metrics", ex)
    deliverables = checks_dir(ex) / "deliverables.txt"
    if deliverables.exists():
        missing = [f.strip() for f in deliverables.read_text().splitlines()
                   if f.strip() and not f.startswith("#") and not glob.glob(str(REPO / f.strip()))]
        if missing:
            return fail("Not submitted. These deliverables are missing: " + " ".join(missing))
    say(f"Running the {ex} checks first (they don't block submitting; your reviewer sees the result either way)…")
    if cmd_check([ex]) != 0:
        say("Some checks fail. Submitting anyway. Say why in the pull request.")
    git("add", "-A")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=REPO).returncode != 0:
        git("commit", "--quiet", "-m", f"{ex}: submit for review")
    n = len(git("tag", "--list", f"{branch}-submitted-*").split())
    tag = f"{branch}-submitted-{n + 1}"
    git("tag", tag)
    if git("remote", "get-url", "origin", check=False):
        git("push", "--quiet", "-u", "origin", branch)
        git("push", "--quiet", "origin", tag)
        remote = re.sub(r"\.git$", "", re.sub(r"^git@github\.com:", "https://github.com/", git("remote", "get-url", "origin")))
        say(f"\nSubmitted {ex} as {tag}.\nOpen the review pull request (first submission only): {remote}/compare/main...{branch}?expand=1")
    else:
        say(f"Submitted {ex} as {tag} locally (no 'origin' remote to push to).")
    say(f"Then mark {ex} as submitted on the website. That reveals the post-submission notes.")
    return 0


def version(cmd: list[str], pattern: str) -> int | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(pattern, out.stdout + out.stderr)
    return int(m.group(1)) if m else None


def cmd_doctor(args: list[str]) -> int:
    problems = 0

    def row(ok: bool | None, what: str, fix: str = "") -> None:
        nonlocal problems
        print({True: "ok  ", False: "FIX ", None: "note"}[ok] + " " + what + (f"\n       {fix}" if fix and ok is not True else ""))
        problems += ok is False

    variants = {(REPO / ex / "VARIANT").read_text().strip() for ex in started() if (REPO / ex / "VARIANT").exists()}
    row(None, "running in a GitHub codespace" if os.environ.get("CODESPACES") else f"running on your own machine ({sys.platform})")
    row(sys.version_info >= (3, 11), f"Python {sys.version.split()[0]}", "Install Python 3.11 or newer.")
    row(shutil.which("git") is not None, "git", "Install git: https://git-scm.com/downloads")
    row(shutil.which("uv") is not None, "uv", "Install uv: https://docs.astral.sh/uv/getting-started/installation/")
    row((COURSE / "checks" / ".venv").exists(), "the checks' tools are installed", "Run: python run.py setup")
    major = version(["node", "--version"], r"v(\d+)") if shutil.which("node") else None
    row(major is not None and major >= 22 or (None if "ts" not in variants else False),
        f"Node {major}" if major else "Node isn't installed (needed for the TypeScript variant)",
        "Install Node 22 or newer: https://nodejs.org/en/download")
    row(shutil.which("resillm") is not None, "resillm (your agent's access, from SPC-04)",
        "See README.md, 'Agent access'.")
    free_gb = shutil.disk_usage(REPO).free / 1e9
    row(free_gb >= 1, f"{free_gb:.0f} GB free on disk", "Free up at least 1 GB.")
    print("\nAll set." if problems == 0 else f"\n{problems} thing(s) to fix above.")
    programme_note()
    return 1 if problems else 0


def programme():
    """The shared updater and this copy's template (.programme/), or (None, None) in a copy made before it existed."""
    import importlib.util
    import json
    if not (REPO / ".programme" / "update.py").exists():
        return None, None
    try:
        template = json.loads((REPO / ".programme" / "manifest.json").read_text())["template"]
    except (OSError, ValueError, KeyError):
        template = "rebuilding-apprenticeship/specification-template"  # a copy made before manifests: update.py was fetched by hand
    spec = importlib.util.spec_from_file_location("programme_update", REPO / ".programme" / "update.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, template


def programme_note() -> None:
    """For doctor: say so if the programme's files have changed since this copy was made or last updated."""
    module, template = programme()
    if module and module.newer_version(REPO, template):
        print("\nnote The programme's files have been updated since your copy. Run: python run.py update")


def cmd_update(args: list[str]) -> int:
    module, template = programme()
    if not module:
        return fail("This repository can't update itself: it was made before `python run.py update` existed, or it's an "
                    "advanced-tier repository. Ask in your cohort's channel.")
    return module.main(REPO, template, args)


COMMANDS = {"setup": cmd_setup, "doctor": cmd_doctor, "start": cmd_start,
            "agent": with_exercise("agent"), "agent-stop": lambda args: spc("agent-stop"),
            "transcripts": with_exercise("transcripts"), "spec-metrics": with_exercise("metrics"),
            "test": with_exercise("test"), "tally": with_exercise("serve"),
            "spec-diff": lambda args: spc("diff"), "spec-dashboard": lambda args: spc("dashboard"),
            "check": cmd_check, "check-all": cmd_check_all, "check-ci": cmd_check_ci, "hooks": cmd_hooks, "submit": cmd_submit, "update": cmd_update}


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        say(HELP)
        return 0
    if argv[0] not in COMMANDS:
        return fail(f"Unknown command '{argv[0]}'.\n\n{HELP}")
    return COMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        sys.exit(f"This needs Python 3.11 or newer; this is {sys.version.split()[0]}. Run `python3 run.py`, or install a newer Python.")
    sys.exit(main(sys.argv[1:]))
