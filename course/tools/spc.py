"""The specification track's commands. Run through run.py; `python run.py` lists them.

  agent EX [--run N]      start resillm if needed and print the command that launches your agent
  agent-stop              stop the resillm this repository started
  transcripts EX          export EX's recorded sessions into EX/transcripts/ (Markdown and JSONL)
  metrics EX              compute EX/metrics.json and print it readably
  test EX [paths]         run the exercise codebase's own tests and your acceptance tests
  serve EX                run the exercise's copy of tally on http://127.0.0.1:8080
  diff                    SPC-10: your acceptance tests against every run, as a table
  dashboard               SPC-11: every exercise's metrics and gap codes in SPC-11/dashboard.md
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))

from harness import acceptance as acc  # noqa: E402
from harness import docs, layout, metrics  # noqa: E402
from harness.transcripts import exercise_sessions, run_number  # noqa: E402

REPO = layout.REPO
STATE = REPO / ".resillm"
LIVE = REPO / "transcripts"
DEFAULT_PORT = 8787
DEFAULT_MODEL = "claude-sonnet-4-5"
INSTALL_HELP = """resillm isn't installed (or isn't on your PATH).

resillm is an open-source proxy that holds your API key, caps spending and records each agent
session for your reviewer. Install it once (needs Go 1.22+):

    git clone https://github.com/maneeshchaturvedi/resillm ~/src/resillm
    cd ~/src/resillm && go install ./cmd/resillm     # puts resillm in $(go env GOPATH)/bin

Then make sure $(go env GOPATH)/bin is on your PATH, or say where the binary is with the RESILLM
environment variable, e.g. RESILLM=/path/to/resillm python run.py agent {ex}
"""


def fail(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    sys.exit(code)


# --- resillm --------------------------------------------------------------------------------------

def find_resillm() -> str | None:
    explicit = os.environ.get("RESILLM")
    if explicit:
        return explicit if Path(explicit).is_file() and os.access(explicit, os.X_OK) else None
    found = shutil.which("resillm")
    if found:
        return found
    for candidate in [Path.home() / "go" / "bin" / "resillm"]:
        if candidate.is_file():
            return str(candidate)
    try:
        gopath = subprocess.run(["go", "env", "GOPATH"], capture_output=True, text=True).stdout.strip()
        if gopath and (Path(gopath) / "bin" / "resillm").is_file():
            return str(Path(gopath) / "bin" / "resillm")
    except FileNotFoundError:
        pass
    return None


def config_text(port: int) -> str:
    """resillm configuration. The key is NOT written here: resillm expands ${ANTHROPIC_API_KEY}
    from the environment it starts in, so the key never lands on disk in this repository."""
    budget_hour = float(os.environ.get("BUDGET_HOUR", "4"))
    budget_day = float(os.environ.get("BUDGET_DAY", "10"))
    upstream = os.environ.get("SPC_UPSTREAM_URL", "")
    model = os.environ.get("SPC_MODEL", DEFAULT_MODEL)
    lines = [
        "# Written by `python run.py agent`. Regenerated on every run; edit .resillm/config.example.yaml's notes, not this.",
        "# Your key is not in this file: resillm reads ${ANTHROPIC_API_KEY} from the shell that started it.",
        "server:",
        '  host: "127.0.0.1"',
        f"  port: {port}",
        f"  metrics_port: {port + 1}",
        "providers:",
        "  anthropic:",
        "    api_key: ${ANTHROPIC_API_KEY}",
    ]
    if upstream:
        lines.append(f'    base_url: "{upstream}"')
    if os.environ.get("OPENAI_API_KEY"):
        lines += ["  openai:", "    api_key: ${OPENAI_API_KEY}"]
    lines += [
        "# OpenAI-compatible agents ask for a model by name; any name falls through to `default`.",
        "models:",
        "  default:",
        "    primary:",
        "      provider: anthropic",
        f"      model: {model}",
        "budget:",
        "  enabled: true",
        f"  max_cost_per_hour: {budget_hour:.2f}",
        f"  max_cost_per_day: {budget_day:.2f}",
        "  alert_threshold: 0.8",
        '  action_on_exceeded: "reject"',
        "transcripts:",
        "  enabled: true",
        f'  dir: "{LIVE}"',
        "  default_session: unsorted",
        "metrics:",
        "  enabled: false",
        "logging:",
        "  level: info",
        "  format: text",
        "  log_requests: false",
        "  log_responses: false",
        "",
    ]
    return "\n".join(lines)


def healthy(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as r:
            return r.status == 200
    except OSError:
        return False


def start_resillm(binary: str, port: int) -> None:
    config = STATE / "config.yaml"
    check = subprocess.run([binary, "--config", str(config), "--validate"], capture_output=True, text=True)
    if check.returncode != 0:
        fail(f"resillm rejected the generated config ({config}):\n{check.stdout}{check.stderr}")
    log = open(STATE / "resillm.log", "ab")
    proc = subprocess.Popen([binary, "--config", str(config)], cwd=REPO, stdout=log, stderr=log,
                            stdin=subprocess.DEVNULL, start_new_session=True)
    (STATE / "resillm.pid").write_text(str(proc.pid))
    for _ in range(50):
        if healthy(port):
            return
        if proc.poll() is not None:
            break
        time.sleep(0.2)
    tail = (STATE / "resillm.log").read_text(errors="replace")[-1500:]
    fail(f"resillm didn't start on port {port}. End of .resillm/resillm.log:\n{tail}")


def next_run(code: str) -> int:
    seen = set()
    for folder in (LIVE, layout.get(code).dir / "transcripts"):
        if folder.is_dir():
            seen |= {n for p in folder.glob(f"{code}-r*.jsonl") if (n := run_number(p.stem, code))}
    return max(seen, default=0) + 1


def prepare_spc10_run(n: int) -> Path:
    """SPC-10: every run gets a fresh copy of the starter in SPC-10/runs/rN, committed on its own."""
    ex = layout.get("SPC-10")
    dest = ex.work(n)
    if dest.exists():
        return dest
    starter = metrics.starter_dir("SPC-10")
    shutil.copytree(starter, dest, ignore=acc.IGNORE)
    (dest / ".starter").write_text(f"{layout.target_of('SPC-10')} {layout.variant_of('SPC-10')} run {n}\n")
    if acc.is_repo(REPO):
        subprocess.run(["git", "add", str(dest)], cwd=REPO, check=True)
        subprocess.run(["git", "commit", "-q", "-m", f"SPC-10: starter for run {n}", "--", str(dest)], cwd=REPO, check=True)
    print(f"Created {docs.rel(dest)} (a fresh copy of the starter) and committed it.")
    return dest


def cmd_agent(args) -> None:
    code = args.ex.upper()
    ex = layout.get(code)
    if not ex.agent:
        fail(f"{code} has no agent runs: its AI policy is OFF.")
    if not (ex.dir / "VARIANT").exists() and code != "SPC-12":
        fail(f"Start the exercise first: python run.py start {code} --variant py (or ts)")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        fail("ANTHROPIC_API_KEY isn't set in this shell. resillm needs your own key:\n"
             + ('    $env:ANTHROPIC_API_KEY = "sk-ant-…"    # PowerShell; then run python run.py agent again\n' if os.name == "nt" else
                "    export ANTHROPIC_API_KEY=sk-ant-…      # then run python run.py agent again\n") +
             "It stays in this shell and in resillm's memory; it is never written to the repository.")
    binary = find_resillm()
    if not binary:
        fail(INSTALL_HELP.format(ex=code))
    port = int(args.port or os.environ.get("RESILLM_PORT") or DEFAULT_PORT)
    STATE.mkdir(exist_ok=True)
    LIVE.mkdir(exist_ok=True)
    (STATE / "config.yaml").write_text(config_text(port))
    os.chmod(STATE / "config.yaml", 0o600)
    if healthy(port):
        print(f"resillm is already running on 127.0.0.1:{port}. (python run.py agent-stop, then python run.py agent, to restart it with a new config.)")
    else:
        start_resillm(binary, port)
        print(f"Started resillm on 127.0.0.1:{port} (log: .resillm/resillm.log, transcripts: transcripts/).")
    run = int(args.run) if args.run else next_run(code)
    session = f"{code}-r{run}"
    if code == "SPC-10":
        workdir = prepare_spc10_run(run)
    else:
        workdir = ex.work(run)
    if workdir is None:
        fail("SPC-12: set `repo` in SPC-12/gate.toml to your service's repository first.")
    where = docs.rel(workdir) if str(workdir).startswith(str(REPO)) else str(workdir)
    model_flag = f" --model {args.model}" if args.model else ""
    headers = f"X-Resillm-Session: {session}"
    if os.name == "nt":
        launch = f"""    cd {where}
    $env:ANTHROPIC_API_KEY = $null
    $env:ANTHROPIC_BASE_URL = "http://127.0.0.1:{port}"
    $env:ANTHROPIC_AUTH_TOKEN = "resillm-placeholder"
    $env:ANTHROPIC_CUSTOM_HEADERS = "{headers}"
    claude{model_flag}

(PowerShell. Clearing ANTHROPIC_API_KEY keeps your real key out of the agent's environment; resillm adds it upstream.)"""
    else:
        launch = f"""    cd {where}
    env -u ANTHROPIC_API_KEY \\
      ANTHROPIC_BASE_URL=http://127.0.0.1:{port} \\
      ANTHROPIC_AUTH_TOKEN=resillm-placeholder \\
      ANTHROPIC_CUSTOM_HEADERS="{headers}" \\
      claude{model_flag}

(`env -u` keeps your real key out of the agent's environment; resillm adds it upstream.)"""
    print(f"""
Run {run} of {code}: session {session}. Every request in it is recorded in transcripts/{session}.jsonl.

In a NEW terminal, from this repository:

{launch}
Give the agent your spec as the first message, e.g. "Implement the spec in ../spec.md. Don't change acceptance/."

Other agents that speak the OpenAI API: base URL http://127.0.0.1:{port}/v1, any placeholder key,
model "default", and the extra header "{headers}" if the tool can send one (otherwise the run is
recorded under the session "unsorted": rename transcripts/unsorted.jsonl to {session}.jsonl after).

When the run ends: commit the agent's output on its own ("{code}: run {run} output"), then
    python run.py transcripts {code} && python run.py spec-metrics {code}
""")


def cmd_agent_stop(args) -> None:
    pidfile = STATE / "resillm.pid"
    if not pidfile.exists():
        print("No resillm started from this repository.")
        return
    pid = int(pidfile.read_text())
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Stopped resillm (pid {pid}).")
    except ProcessLookupError:
        print("resillm had already stopped.")
    pidfile.unlink()


def export_one(binary: str | None, session: str, dest: Path) -> list[str]:
    dest.mkdir(parents=True, exist_ok=True)
    made = []
    if binary:
        for fmt in ("jsonl", "md"):
            out = subprocess.run([binary, "transcript", "export", "--dir", str(LIVE), "--session", session, "--format", fmt],
                                 capture_output=True)
            if out.returncode != 0:
                fail(f"resillm transcript export failed for {session}:\n{out.stderr.decode(errors='replace')}")
            (dest / f"{session}.{fmt}").write_bytes(out.stdout)
            made.append(f"{session}.{fmt}")
    else:
        shutil.copyfile(LIVE / f"{session}.jsonl", dest / f"{session}.jsonl")
        made.append(f"{session}.jsonl (no Markdown: resillm isn't installed)")
    return made


def cmd_transcripts(args) -> None:
    code = args.ex.upper()
    ex = layout.get(code)
    sessions = sorted((p.stem for p in LIVE.glob(f"{code}-r*.jsonl")), key=lambda s: run_number(s, code) or 0) if LIVE.is_dir() else []
    if not sessions:
        already = list((ex.dir / "transcripts").glob("*.jsonl")) if (ex.dir / "transcripts").is_dir() else []
        print(f"No recorded sessions for {code} in transcripts/." + (f" {len(already)} already exported in {code}/transcripts/." if already else
              f" Start a run with python run.py agent {code}."))
        return
    binary = find_resillm()
    for s in sessions:
        made = export_one(binary, s, ex.dir / "transcripts")
        print(f"Exported {s} -> {code}/transcripts/: {', '.join(made)}")


def cmd_metrics(args) -> None:
    code = args.ex.upper()
    try:
        path, data = metrics.write(code, history=not args.quick)
    except LookupError as e:
        fail(str(e))
    print(metrics.describe(data))
    print(f"\nWrote {docs.rel(path)}.")


def cmd_test(args) -> None:
    code = args.ex.upper()
    ex = layout.get(code)
    try:
        variant = layout.variant_of(code)
    except LookupError as e:
        fail(str(e))
    workdir = ex.work(args.run) if code == "SPC-10" and args.run else ex.work()
    if workdir is None or not workdir.exists():
        fail(f"{code} has no codebase folder (or SPC-10 needs RUN=n).")
    folders = args.paths or [d for d in ("tests", "characterisation", "acceptance") if (workdir / d).exists()]
    r = acc.run_tests(workdir, variant, folders)
    print(r.output)
    sys.exit(0 if r.ok else 1)


def cmd_serve(args) -> None:
    code = args.ex.upper()
    ex = layout.get(code)
    variant = layout.variant_of(code)
    workdir = ex.work()
    if layout.target_of(code) != "tally":
        fail(f"{code}'s codebase isn't a server.")
    if variant == "py":
        os.execv(sys.executable, [sys.executable, "-c", f"import sys; sys.path.insert(0, {str(workdir)!r}); "
                                  "sys.argv=['tally','serve']+sys.argv[1:]; from tally.__main__ import main; main()", *args.rest])
    node = acc.node()
    os.execv(node, [node, "--experimental-strip-types", "--no-warnings", str(workdir / "src" / "main.ts"), "serve", *args.rest])


def cmd_diff(args) -> None:
    ex = layout.get("SPC-10")
    variant = layout.variant_of("SPC-10")
    rows = []
    for w in metrics.workdirs("SPC-10"):
        with acc.tempdir() as tmp:
            tree = acc.overlay(w, ex.dir, ["acceptance"], Path(tmp) / "t")
            r = acc.run_tests(tree, variant, ["acceptance"])
            failing = sorted(set(l.split("::")[-1].split(" ")[0] for l in r.output.splitlines() if l.startswith("FAILED ")))
            if variant == "ts":
                failing = sorted({l.strip()[2:].strip() for l in r.output.splitlines() if l.strip().startswith("✖ ")} - {"failing tests:"})
            rows.append((w.name, r.summary, ", ".join(failing[:6])))
    if not rows:
        fail("No runs yet: python run.py agent SPC-10 creates SPC-10/runs/r1 and the command for run 1.")
    print("| Run | Acceptance tests | Failing |\n|---|---|---|")
    for name, summary, failing in rows:
        print(f"| {name} | {summary} | {failing or '—'} |")


def cmd_dashboard(args) -> None:
    out = ["# My spec dashboard", "", "Generated by `python run.py spec-dashboard` from each exercise's metrics.json and retrospectives.", "",
           "| Exercise | Runs | Runs to green | Model requests | Prompts | Cost | Spec revisions | Acceptance now | Gap codes |",
           "|---|---|---|---|---|---|---|---|---|"]
    profile: dict[str, int] = {}
    for code, ex in layout.EXERCISES.items():
        if not ex.agent or not (ex.dir / "VARIANT").exists() and code != "SPC-12":
            continue
        try:
            _, data = metrics.write(code, history=True)
        except Exception as e:  # noqa: BLE001
            out.append(f"| {code} | couldn't compute: {e} |||||||| ")
            continue
        t = data["totals"]
        accs = data.get("acceptance") or []
        now = ", ".join("pass" if a.get("now", {}).get("passed") else "fail" for a in accs) or "—"
        rtg = data.get("runs_to_green")
        codes = ", ".join(f"{k}×{v}" for k, v in sorted(data["gap_codes"].items())) or "—"
        for k, v in data["gap_codes"].items():
            profile[k] = profile.get(k, 0) + v
        out.append(f"| {code} | {t['runs']} | {rtg if rtg is not None else '—'} | {t['agent_requests']} | {t['prompts']} | "
                   f"${t['cost_usd']:.2f} | {data['spec_revisions']} | {now} | {codes} |")
    out += ["", "## Gap profile (all retrospectives)", "", "| Gap code | Count |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in sorted(profile.items(), key=lambda kv: -kv[1])] or ["| (none yet) | |"]
    dest = layout.get("SPC-11").dir / "dashboard.md"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text("\n".join(out) + "\n")
    print("\n".join(out))
    print(f"\nWrote {docs.rel(dest)}.")


# --- start ----------------------------------------------------------------------------------------

def git_ok() -> bool:
    return acc.is_repo(REPO)


def copy_starter(code: str, dest: Path, target: str, variant: str, label: str = "") -> bool:
    if dest.exists():
        return False
    shutil.copytree(layout.TARGETS / target / variant, dest, ignore=acc.IGNORE)
    (dest / ".starter").write_text(f"{target} {variant}{label}\n")
    (dest / "acceptance").mkdir(exist_ok=True)
    keep = dest / "acceptance" / ".gitkeep"
    keep.write_text("")
    print(f"Created {docs.rel(dest)} (a copy of course/targets/{target}/{variant})")
    return True


def cmd_start(args) -> None:
    code = args.ex.upper()
    ex = layout.get(code)
    variant = args.variant or ((ex.dir / "VARIANT").read_text().strip() if (ex.dir / "VARIANT").exists() else "")
    needs_variant = code not in ("SPC-11", "SPC-12")
    if needs_variant and variant not in ("py", "ts"):
        fail(f"Choose the language for this exercise: python run.py start {code} --variant py (or VARIANT=ts)" if not variant
             else f"VARIANT must be py or ts, not '{variant}'.")
    ex.dir.mkdir(exist_ok=True)
    exercises = REPO / ".exercises"
    started = exercises.read_text().split() if exercises.exists() else []
    if code not in started:
        with exercises.open("a") as f:
            f.write(code + "\n")
    committed: list[str] = [".exercises"]
    if needs_variant:
        (ex.dir / "VARIANT").write_text(variant + "\n")
        committed.append(f"{code}/VARIANT")
    if code == "SPC-10":
        target = args.target or layout.target_of(code) or "tally"
        if target not in ("tally", "dispatch"):
            fail("TARGET must be tally (your SPC-04 spec) or dispatch (your SPC-06 spec).")
        (ex.dir / "TARGET").write_text(target + "\n")
        committed.append(f"{code}/TARGET")
        (ex.dir / "runs").mkdir(exist_ok=True)
        source = REPO / ("SPC-04/tally" if target == "tally" else "SPC-06/dispatch") / "acceptance"
        dest = ex.dir / "acceptance"
        if not dest.exists():
            if source.exists() and any(source.iterdir()):
                shutil.copytree(source, dest, ignore=acc.IGNORE)
                print(f"Copied your acceptance tests from {docs.rel(source)} to {code}/acceptance/.")
            else:
                dest.mkdir()
                print(f"Put your acceptance tests in {code}/acceptance/ (copy them from your SPC-04 or SPC-06 work).")
    elif ex.target:
        for run_dir, label in ([(ex.dir / "run1", " run 1")] if code == "SPC-01" else []) + [(ex.work(), "")]:
            if copy_starter(code, run_dir, ex.target, variant, label):
                committed.append(docs.rel(run_dir))
    for dest, tmpl in ex.stubs.items():
        d = REPO / dest
        if not d.exists():
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / tmpl, d)
            print(f"Created {dest}")
    if git_ok():
        subprocess.run(["git", "add", "--", *committed], cwd=REPO, check=True)
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=REPO).returncode != 0:
            subprocess.run(["git", "commit", "-q", "-m", f"{code}: starter", "--", *committed], cwd=REPO, check=True)
            print(f"Committed the starter ({code}: starter). Your acceptance tests are compared against it.")
    print(f"\nBrief:   course/briefs/{code}.md")
    if ex.agent:
        print(f"Agent:   python run.py agent {code}")
    print(f"Checks:  python run.py check {code}")


def main() -> None:
    p = argparse.ArgumentParser(prog="spc")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("agent")
    a.add_argument("ex")
    a.add_argument("--run")
    a.add_argument("--port")
    a.add_argument("--model")
    sub.add_parser("agent-stop")
    t = sub.add_parser("transcripts")
    t.add_argument("ex")
    m = sub.add_parser("metrics")
    m.add_argument("ex")
    m.add_argument("--quick", action="store_true", help="skip replaying history for runs-to-green")
    te = sub.add_parser("test")
    te.add_argument("ex")
    te.add_argument("--run", type=int)
    te.add_argument("paths", nargs="*")
    s = sub.add_parser("serve")
    s.add_argument("ex")
    s.add_argument("rest", nargs=argparse.REMAINDER)
    st = sub.add_parser("start")
    st.add_argument("ex")
    st.add_argument("--variant", default="")
    st.add_argument("--target", default="")
    sub.add_parser("diff")
    sub.add_parser("dashboard")
    args = p.parse_args()
    {"agent": cmd_agent, "agent-stop": cmd_agent_stop, "transcripts": cmd_transcripts, "metrics": cmd_metrics, "test": cmd_test,
     "serve": cmd_serve, "start": cmd_start, "diff": cmd_diff, "dashboard": cmd_dashboard}[args.cmd](args)


if __name__ == "__main__":
    try:
        main()
    except LookupError as e:
        fail(str(e))
