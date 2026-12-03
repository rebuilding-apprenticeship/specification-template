"""SPC-10 · Same spec, three runs."""

from __future__ import annotations

from harness import common as c
from harness import docs, layout, metrics

EX = "SPC-10"


def _runs():
    c.started(EX)
    return metrics.workdirs(EX)


def test_round_one_runs_exist():
    runs = _runs()
    if len(runs) < 4:
        c.fail(f"SPC-10/runs/ has {len(runs)} run folder(s); round 1 needs four (three with your usual model, one with another).\n"
               "python run.py agent SPC-10 creates the next run folder and prints the command; use MODEL=… for run 4.")


def test_one_round_one_run_used_a_different_model():
    sessions = c.transcripts(EX, 4)
    models = [set(s.models) for s in sessions[:4]]
    if len(set().union(*models)) < 2:
        c.fail(f"Runs 1 to 4 all used the same model(s): {sorted(set().union(*models))}. The brief asks for one run with a "
               "different model: python run.py agent SPC-10 --run 4 --model <another model>.")


def test_acceptance_tests_fail_on_starter():
    runs = _runs()
    if not runs:
        c.fail("No runs yet.")
    c.acceptance_fail_on_starter(EX, runs[0])


def test_differences_table():
    rows, found = docs.table_rows(layout.REPO / "SPC-10/differences.md", "round 1",
                                  ["behaviour", "runs", "confirming test", "permitted", "acceptable"], 2)
    found += docs.filled_sections(layout.REPO / "SPC-10/differences.md", "differences.md", ["Round 2"], 15)
    c.problems(found)


def test_revised_spec():
    c.spec("SPC-10/spec-v2.md")


def test_round_two_runs():
    sessions = c.transcripts(EX, 7)
    if len(_runs()) < 7:
        c.fail("Round 2 needs three more runs (runs 5 to 7) with the revised spec.")


def test_reflection():
    c.problems(docs.word_limit(layout.REPO / "SPC-10/reflection.md", 200))


def test_metrics_recorded():
    c.transcripts(EX, 4)
    c.metrics_recorded(EX)
