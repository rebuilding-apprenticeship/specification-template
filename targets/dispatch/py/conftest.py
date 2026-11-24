"""Test fixtures. The db is module-level, so it is reset before every test.

Times may be given as aware datetimes or as "2026-03-02T09:00:00Z" strings.

  at                 at("2026-03-02T09:00:00Z") -> aware UTC datetime
  add_driver         add_driver(id, lat, lon, vehicle="van", max_jobs=3, active=True, last_assigned_at=None, name=None) -> driver dict
  add_shift          add_shift(driver_id, start, end=None) -> shift dict
  add_job            add_job(id, pickup_lat, pickup_lon, drop_lat, drop_lon, size="small", priority="normal",
                             created_at="2026-03-02T08:00:00Z", status="pending", driver_id=None) -> job dict
  add_cancellation   add_cancellation(driver_id, at, job_id=None) -> cancellation dict
  complete_job       complete_job(job_id, at)   (the job must be assigned; its dropoff becomes the driver's position)
"""
from datetime import datetime

import pytest

from dispatch import assign, db, logfmt


def _t(v):
    if v is None or isinstance(v, datetime):
        return v
    return logfmt.parse_ts(v)


@pytest.fixture(autouse=True)
def _fresh_db():
    db.reset()
    yield
    db.reset()


@pytest.fixture
def at():
    return _t


@pytest.fixture
def add_driver():
    def _add(id, lat, lon, vehicle="van", max_jobs=3, active=True, last_assigned_at=None, name=None):
        d = {"id": id, "name": name or id, "lat": lat, "lon": lon, "vehicle": vehicle, "active": active,
             "max_jobs": max_jobs, "last_assigned_at": _t(last_assigned_at)}
        db.drivers[id] = d
        return d
    return _add


@pytest.fixture
def add_shift():
    def _add(driver_id, start, end=None):
        s = {"driver_id": driver_id, "start": _t(start), "end": _t(end)}
        db.shifts.append(s)
        return s
    return _add


@pytest.fixture
def add_job():
    def _add(id, pickup_lat, pickup_lon, drop_lat, drop_lon, size="small", priority="normal",
             created_at="2026-03-02T08:00:00Z", status="pending", driver_id=None):
        j = {"id": id, "pickup_lat": pickup_lat, "pickup_lon": pickup_lon, "drop_lat": drop_lat,
             "drop_lon": drop_lon, "size": size, "priority": priority, "created_at": _t(created_at),
             "status": status, "driver_id": driver_id, "assigned_at": None, "completed_at": None}
        db.jobs[id] = j
        return j
    return _add


@pytest.fixture
def add_cancellation():
    def _add(driver_id, at, job_id=None):
        c = {"driver_id": driver_id, "job_id": job_id, "at": _t(at)}
        db.cancellations.append(c)
        return c
    return _add


@pytest.fixture
def complete_job():
    def _complete(job_id, at):
        assign.complete_job(job_id, _t(at))
    return _complete
