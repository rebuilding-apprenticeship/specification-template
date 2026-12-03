"""Running your acceptance tests, and reading the order of your commits.

Two questions, answered separately:
  red/green   Do the acceptance tests fail on the starter codebase and pass on yours?
  order       Were they committed before the implementation (tests first), on their own?
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import io
from dataclasses import dataclass, field
from pathlib import Path

IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "node_modules", "*.pyc", ".venv")
PART = re.compile(r"part[-_ ]?(\d+)", re.I)


@dataclass
class RunResult:
    ok: bool
    passed: int
    failed: int
    output: str
    collected: bool = True

    @property
    def summary(self) -> str:
        if not self.collected:
            return "no tests found"
        return f"{self.passed} passed, {self.failed} failed"


def node() -> str:
    return os.environ.get("NODE") or shutil.which("node") or "node"


def test_files(folder: Path, variant: str) -> list[Path]:
    if not folder.is_dir():
        return []
    pattern = "test_*.py" if variant == "py" else "*.test.ts"
    return sorted(p for p in folder.rglob(pattern) if "node_modules" not in p.parts)


def run_tests(workdir: Path, variant: str, folders: list[str], timeout: int = 300) -> RunResult:
    """Run the test files under workdir/<folder> for each folder, with the variant's runner."""
    files = [f for d in folders for f in test_files(workdir / d, variant)]
    if not files:
        return RunResult(False, 0, 0, "", collected=False)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TZ="UTC")
    if variant == "py":
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(workdir),
               *[str(f.relative_to(workdir)) for f in files]]
    else:
        cmd = [node(), "--experimental-strip-types", "--no-warnings", "--test", "--test-concurrency=1",
               *[str(f.relative_to(workdir)) for f in files]]
    try:
        p = subprocess.run(cmd, cwd=workdir, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        return RunResult(False, 0, 0, f"timed out after {timeout} s\n{e.stdout or ''}")
    out = p.stdout + p.stderr
    return RunResult(p.returncode == 0, *_counts(out, variant), out)


def run_command(workdir: Path, command: str, timeout: int = 600) -> RunResult:
    """SPC-12: your own test command, run by the shell in workdir."""
    try:
        p = subprocess.run(command, shell=True, cwd=workdir, capture_output=True, text=True, timeout=timeout,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    except subprocess.TimeoutExpired as e:
        return RunResult(False, 0, 0, f"timed out after {timeout} s\n{e.stdout or ''}")
    out = p.stdout + p.stderr
    passed, failed = _counts(out, "any")
    return RunResult(p.returncode == 0, passed, failed, out)


def _counts(out: str, variant: str) -> tuple[int, int]:
    def last(pattern: str) -> int:
        found = re.findall(pattern, out)
        return int(found[-1]) if found else 0
    passed = last(r"(\d+) passed") or last(r"[ℹ#] pass (\d+)")
    failed = last(r"(\d+) failed") + last(r"(\d+) errors?\b") or last(r"[ℹ#] fail (\d+)")
    return passed, failed


def overlay(starter: Path, workdir: Path, folders: list[str], dest: Path) -> Path:
    """A copy of the starter with workdir's test folders on top: 'your tests, on the code you started from'."""
    shutil.copytree(starter, dest, ignore=IGNORE)
    for d in folders:
        if (dest / d).exists():
            shutil.rmtree(dest / d)
        if (workdir / d).exists():
            shutil.copytree(workdir / d, dest / d, ignore=IGNORE)
    return dest


# --- git ---------------------------------------------------------------------------------------

def git(root: Path, *args: str) -> str:
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or f"git {' '.join(args)} failed")
    return p.stdout


def is_repo(root: Path) -> bool:
    try:
        git(root, "rev-parse", "HEAD")
        return True
    except (RuntimeError, FileNotFoundError):
        return False


@dataclass
class Commit:
    sha: str
    time: int
    subject: str
    files: list[str]

    @property
    def short(self) -> str:
        return f"{self.sha[:8]} ({self.subject[:50]})"


def history(root: Path, path: str) -> list[Commit]:
    """Commits touching path, oldest first, with the files each changed (merges excluded)."""
    out = git(root, "log", "--reverse", "--no-merges", "--format=%x00%H%x01%ct%x01%s", "--name-only", "--", path or ".")
    commits = []
    for chunk in out.split("\x00")[1:]:
        head, _, rest = chunk.partition("\n")
        sha, ts, subject = head.split("\x01", 2)
        commits.append(Commit(sha, int(ts), subject, [l for l in rest.splitlines() if l.strip()]))
    return commits


def materialise(root: Path, sha: str, path: str, dest: Path) -> Path:
    """The tree of `path` at commit `sha`, written under dest. Returns dest/path."""
    data = subprocess.run(["git", "archive", "--format=tar", sha, "--", path or "."], cwd=root, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")
    return dest / path if path else dest


@dataclass
class Order:
    base: Commit | None = None
    tests: dict[str, Commit] = field(default_factory=dict)  # group -> commit that first added its tests
    impl: list[Commit] = field(default_factory=list)       # commits after base changing implementation files
    test_edits_after_impl: int = 0
    problems: list[str] = field(default_factory=list)


def classify(files: list[str], workdir: str, test_dirs: list[str], impl_dirs: list[str] | None = None) -> tuple[list[str], list[str]]:
    """(test files, implementation files) among a commit's changed files."""
    pre = (workdir.rstrip("/") + "/") if workdir else ""
    tests, impl = [], []
    for f in files:
        if pre and not f.startswith(pre):
            continue
        rel = f[len(pre):]
        if any(rel == d or rel.startswith(d.rstrip("/") + "/") for d in test_dirs):
            tests.append(rel)
        elif rel in (".starter",) or "__pycache__" in rel or rel.endswith(".md"):
            continue
        elif impl_dirs is None or any(rel == d or rel.startswith(d.rstrip("/") + "/") for d in impl_dirs):
            impl.append(rel)
    return tests, impl


def order(root: Path, workdir: str, acceptance_dir: str, other_test_dirs: list[str] | None = None,
          impl_dirs: list[str] | None = None, base_sha: str | None = None, by_part: bool = False) -> Order:
    """Tests first: for each group of acceptance tests (one group, or one per part for SPC-05), the
    commit that first added them changes no implementation file, and implementation follows it."""
    o = Order()
    test_dirs = [acceptance_dir, *(other_test_dirs or [])]
    commits = history(root, workdir)
    if base_sha:
        full = git(root, "rev-parse", base_sha).strip()
        idx = next((i for i, c in enumerate(commits) if c.sha == full), None)
        if idx is None:
            ancestors = set(git(root, "rev-list", full).split())
            idx = max((i for i, c in enumerate(commits) if c.sha in ancestors), default=-1)
            o.base = Commit(full, 0, "base", [])
        else:
            o.base = commits[idx]
        commits = commits[idx + 1:]
    else:
        starter = [i for i, c in enumerate(commits) if any(f.endswith("/.starter") or f == ".starter" for f in c.files)]
        if starter:
            o.base = commits[starter[0]]
            commits = commits[starter[0] + 1:]
        elif commits:
            o.base = commits[0]
            commits = commits[1:]
    first_impl_index = None
    for i, c in enumerate(commits):
        tests, impl = classify(c.files, workdir, test_dirs, impl_dirs)
        acc = [t for t in tests if t == acceptance_dir or t.startswith(acceptance_dir.rstrip("/") + "/")]
        for t in acc:
            group = (m.group(1) if (m := PART.search(Path(t).name)) else "?") if by_part else "all"
            o.tests.setdefault(group, c)
        if impl:
            o.impl.append(c)
            if first_impl_index is None:
                first_impl_index = i
        if acc and first_impl_index is not None and first_impl_index < i and c not in o.tests.values():
            o.test_edits_after_impl += 1
    index = {c.sha: i for i, c in enumerate(commits)}
    if not o.tests:
        o.problems.append(f"No commit adds tests under {workdir}/{acceptance_dir}/. Commit your acceptance tests on their own, before the agent runs.")
        return o
    for group, t in sorted(o.tests.items()):
        label = "your acceptance tests" if group == "all" else f"part {group}'s acceptance tests"
        _, impl = classify(t.files, workdir, test_dirs, impl_dirs)
        if impl:
            o.problems.append(
                f"{label} were first committed in {t.short} together with implementation files "
                f"({', '.join(impl[:4])}{'…' if len(impl) > 4 else ''}). Commit tests on their own first, then the agent's work.")
        if not any(index[c.sha] > index[t.sha] for c in o.impl):
            o.problems.append(f"No implementation commit comes after {label} ({t.short}). Commit the agent's output after the tests.")
    first_tests = min(o.tests.values(), key=lambda c: index[c.sha])
    if o.impl and index[o.impl[0].sha] < index[first_tests.sha]:
        o.problems.append(f"Implementation was committed in {o.impl[0].short} before any acceptance test ({first_tests.short}). Tests come first.")
    return o


def shell_join(cmd: list[str]) -> str:
    return " ".join(shlex.quote(c) for c in cmd)


def tempdir() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory(prefix="spc-")
