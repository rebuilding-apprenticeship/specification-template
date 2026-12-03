from dispatch import db
from dispatch.assign import assign_job
from dispatch.geo import haversine


def test_haversine():
    # Trafalgar Square to Tower Bridge, roughly
    assert 3.4 < haversine(51.5080, -0.1281, 51.5055, -0.0754) < 3.8


def test_nearest_driver_gets_it(at, add_driver, add_shift, add_job):
    add_driver("D001", 51.50, -0.12)
    add_driver("D002", 51.55, -0.12)
    add_shift("D001", "2026-03-02T07:00:00Z")
    add_shift("D002", "2026-03-02T07:00:00Z")
    add_job("J1001", 51.501, -0.121, 51.52, -0.10)
    assert assign_job("J1001", at("2026-03-02T09:00:00Z")) == "D001"
    assert db.jobs["J1001"]["status"] == "assigned"
    assert db.outbox == [{"driver_id": "D001", "job_id": "J1001"}]


def test_nobody_on_shift(at, add_driver, add_job):
    add_driver("D001", 51.50, -0.12)
    add_job("J1001", 51.501, -0.121, 51.52, -0.10)
    assert assign_job("J1001", at("2026-03-02T09:00:00Z")) is None
    assert db.manual_queue[0]["reason"] == "no_eligible_driver"
