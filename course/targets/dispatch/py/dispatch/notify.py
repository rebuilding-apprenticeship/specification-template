"""Tell a driver they have a new job.

There is no push. The driver app polls GET /driver/jobs/new every 30 seconds and
drains whatever is in the outbox for that driver. (Push via the old SMS gateway
was switched off in 2020.)
"""
from dispatch import db

POLL_SECONDS = 30


def notify_driver(driver_id, job_id):
    db.outbox.append({"driver_id": driver_id, "job_id": job_id})


def pending_for(driver_id):
    """What the app would get on its next poll. Drains the outbox for that driver."""
    mine = [m for m in db.outbox if m["driver_id"] == driver_id]
    db.outbox[:] = [m for m in db.outbox if m["driver_id"] != driver_id]
    return [m["job_id"] for m in mine]
