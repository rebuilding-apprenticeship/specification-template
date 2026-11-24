"""Background work. `run_once(app, now)` runs every job once, as if it were `now`.

Production runs `python -m tally worker`, which calls run_once every 10 seconds. Jobs must be safe to
run twice for the same instant: the worker can crash after doing a job and before recording it.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

Job = Callable[["App", datetime], None]  # noqa: F821


def expire_idempotency_keys(app, now: datetime) -> None:
    """Idempotency keys are kept for 24 hours. (Keys don't record their age yet, so this is a no-op seam.)"""
    _ = now - timedelta(hours=24)


JOBS: list[Job] = [expire_idempotency_keys]


def run_once(app, now: datetime | None = None) -> None:
    when = now or app.clock.now()
    for job in JOBS:
        job(app, when)
