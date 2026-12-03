"""python -m dispatch demo   - runs a small morning through assign and prints the log."""
import sys

from dispatch import assign, db, logfmt

T = logfmt.parse_ts


def _driver(did, lat, lon, vehicle="van", max_jobs=3):
    db.drivers[did] = {"id": did, "name": did, "lat": lat, "lon": lon, "vehicle": vehicle,
                       "active": True, "max_jobs": max_jobs, "last_assigned_at": None}
    db.shifts.append({"driver_id": did, "start": T("2026-03-02T07:00:00Z"), "end": None})


def _job(jid, plat, plon, dlat, dlon, created, size="small", priority="normal"):
    db.jobs[jid] = {"id": jid, "pickup_lat": plat, "pickup_lon": plon, "drop_lat": dlat, "drop_lon": dlon,
                    "size": size, "priority": priority, "created_at": T(created),
                    "status": "pending", "driver_id": None, "assigned_at": None, "completed_at": None}


def demo():
    db.reset()
    _driver("D017", 51.5072, -0.1276)
    _driver("D021", 51.5450, -0.0553, vehicle="bike")
    _driver("D030", 51.4613, -0.1156)
    _job("J1001", 51.5150, -0.1400, 51.5390, -0.1426, "2026-03-02T08:50:00Z")
    _job("J1002", 51.4543, -0.9781, 51.5130, -0.3050, "2026-03-02T08:51:00Z")
    _job("J1003", 51.5480, -0.0700, 51.5416, -0.0030, "2026-03-02T08:52:00Z", size="large")
    _job("J1004", 51.4700, -0.4543, 51.4680, -0.3610, "2026-03-02T08:55:00Z", priority="urgent")
    assign.assign_pending(T("2026-03-02T09:00:00Z"))
    assign.complete_job("J1001", T("2026-03-02T09:40:00Z"))
    _job("J1005", 51.5420, -0.1450, 51.5136, -0.1365, "2026-03-02T09:45:00Z", size="large")
    assign.assign_pending(T("2026-03-02T10:00:00Z"))
    return list(db.log_lines)


def main(argv):
    if not argv or argv[0] != "demo":
        print("usage: python -m dispatch demo")
        return 2
    for line in demo():
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
