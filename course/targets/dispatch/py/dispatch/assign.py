"""Job assignment.

Picks a driver for a job: the nearest driver who is free, on shift and has the
right vehicle, with a bit of weighting so one driver doesn't get everything.

Logistics team, 2019. Called from the ops console ("Assign" button) and from the
cron that runs assign_pending() every minute.
"""
from datetime import datetime, timedelta, timezone

from dispatch import db, geo, logfmt, notify, shifts

CONFIG = {
    "MAX_RADIUS_KM": 15,
    "TZ_OFFSET": 1,          # ops are in London (BST)
    "CANCEL_PENALTY": 5.0,
    "LOAD_WEIGHT": 2.5,      # per job the driver is already carrying
    "DEFAULT_MAX_JOBS": 3,
}

# used when a driver has never been assigned anything
NEVER = datetime(1970, 1, 1, tzinfo=timezone.utc)

# TODO(2020-03, pk): move CONFIG into the settings service once it exists


def activeJobs(driver_id):
    n = 0
    for j in db.jobs.values():
        if j["driver_id"] == driver_id and j["status"] == "assigned":
            n += 1
    return n


def get_position(driver):
    """Where the driver is now: the dropoff of the last job they finished, or
    their depot if they haven't finished one."""
    last = None
    for j in db.jobs.values():
        if j["driver_id"] != driver["id"] or j["status"] != "done":
            continue
        if last is None or j["completed_at"] > last["completed_at"]:
            last = j
    if last is None:
        return driver["lat"], driver["lon"]
    return last["drop_lat"], last["drop_lon"]


def had_recent_cancel(driver_id, now):
    # cancellations in the last 24 hours
    local_now = now + timedelta(hours=CONFIG["TZ_OFFSET"])  # ops are in London
    since = local_now - timedelta(hours=24)
    for c in db.cancellations:
        if c["driver_id"] == driver_id and c["at"] >= since:
            return True
    return False


def _score_v1(dist, n_active):
    # original 2019 scoring, before the cancellation penalty. not called any more
    return dist * 1.2 + n_active * 3


def assign_job(job_id, now):
    """Assign one job. Returns the driver id, or None if it went to the manual queue."""
    job = db.jobs[job_id]
    if job["status"] != "pending":
        # already dealt with (ops console double-click) - leave it alone
        return job.get("driver_id")

    def is_eligible(d):
        if not d["active"]:
            return False
        if not shifts.on_shift(d["id"], now):
            return False
        if job["size"] == "large" and d["vehicle"] != "van":
            return False
        max_jobs = d.get("max_jobs", CONFIG["DEFAULT_MAX_JOBS"])
        if activeJobs(d["id"]) >= max_jobs:
            return False
        return True

    def calcScore(d, dist, n_active):
        score = dist + CONFIG["LOAD_WEIGHT"] * n_active
        # score = dist + n_active * 3
        if had_recent_cancel(d["id"], now):
            score += CONFIG["CANCEL_PENALTY"]
        return score

    def in_radius(radius):
        found = []
        for d in eligible:
            lat, lon = get_position(d)
            dist = geo.haversine(lat, lon, job["pickup_lat"], job["pickup_lon"])
            if dist > radius:
                continue
            n = activeJobs(d["id"])
            found.append({"driver": d, "dist": dist, "active": n, "score": calcScore(d, dist, n)})
        return found

    def pick(cands):
        best = None
        for c in cands:
            c["rounded"] = round(c["score"], 1)
            if best is None:
                best = c
                continue
            if c["rounded"] < best["rounded"]:
                best = c
            elif c["rounded"] == best["rounded"]:
                # same score: give it to whoever has waited longest for a job
                a = c["driver"]["last_assigned_at"] or NEVER
                b = best["driver"]["last_assigned_at"] or NEVER
                if a < b:
                    best = c
                elif a == b and c["driver"]["id"] < best["driver"]["id"]:
                    best = c
        return best

    eligible = []
    for d in sorted(db.drivers.values(), key=lambda d: d["id"]):
        if is_eligible(d):
            eligible.append(d)

    if not eligible:
        to_manual(job, "no_eligible_driver", now)
        return None

    radius = CONFIG["MAX_RADIUS_KM"]
    cands = in_radius(radius)
    if not cands and job["priority"] == "urgent":
        radius = radius * 2
        logfmt.log(now, "widen", job=job["id"], radius=radius)
        cands = in_radius(radius)

    if not cands:
        to_manual(job, "no_driver_in_radius", now)
        return None

    best = pick(cands)

    tied = [c["driver"]["id"] for c in cands if c["rounded"] == best["rounded"]]
    if len(tied) > 1:
        # ops asked for this after the Hackney complaints (2019)
        logfmt.log(now, "tie", job=job["id"], score=logfmt.f1(best["score"]), drivers=",".join(sorted(tied)))

    driver = best["driver"]
    job["status"] = "assigned"
    job["driver_id"] = driver["id"]
    job["assigned_at"] = now
    driver["last_assigned_at"] = now
    db.history.append({"job_id": job["id"], "driver_id": driver["id"], "at": now, "score": best["score"]})
    notify.notify_driver(driver["id"], job["id"])
    logfmt.log(
        now, "assign",
        job=job["id"], driver=driver["id"],
        score=logfmt.f1(best["score"]), dist=logfmt.f1(best["dist"]), active=best["active"],
    )
    return driver["id"]


def to_manual(job, reason, now):
    job["status"] = "manual"
    job["driver_id"] = None
    db.manual_queue.append({"job_id": job["id"], "reason": reason, "at": now})
    logfmt.log(now, "manual", job=job["id"], reason=reason)


def assign_pending(now):
    """Run every pending job through assign_job. Urgent first, then oldest."""
    todo = [j for j in db.jobs.values() if j["status"] == "pending"]
    todo.sort(key=lambda j: (0 if j["priority"] == "urgent" else 1, j["created_at"], j["id"]))
    logfmt.log(now, "run", pending=len(todo))
    results = []
    for j in todo:
        results.append((j["id"], assign_job(j["id"], now)))
    return results


def complete_job(job_id, at):
    job = db.jobs[job_id]
    if job["status"] != "assigned":
        raise ValueError("job %s is %s, not assigned" % (job_id, job["status"]))
    job["status"] = "done"
    job["completed_at"] = at
    logfmt.log(at, "done", job=job_id, driver=job["driver_id"])


def driverCancelled(job_id, at):
    """Driver dropped an assigned job. It goes back to pending for the next run."""
    job = db.jobs[job_id]
    if job["status"] != "assigned":
        raise ValueError("job %s is %s, not assigned" % (job_id, job["status"]))
    db.cancellations.append({"driver_id": job["driver_id"], "job_id": job_id, "at": at})
    logfmt.log(at, "cancel", job=job_id, driver=job["driver_id"])
    job["status"] = "pending"
    job["driver_id"] = None
    job["assigned_at"] = None


def stats():
    by_status = {}
    for j in db.jobs.values():
        by_status[j["status"]] = by_status.get(j["status"], 0) + 1
    return by_status
