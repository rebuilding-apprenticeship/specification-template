"""Regenerates ../logs/assignments-sample.log by replaying a day and a bit of
(made up) traffic through the real code.

    python -m dispatch._gen_sample_log            # writes the file
    python -m dispatch._gen_sample_log --stdout   # prints instead
"""
import os
import sys

from dispatch import assign, db, logfmt

T = logfmt.parse_ts

# a few places in and around London
PLACES = {
    "vauxhall": (51.4861, -0.1253),
    "hackney": (51.5450, -0.0553),
    "hackney2": (51.5452, -0.0558),
    "dalston": (51.5462, -0.0751),
    "camden": (51.5390, -0.1426),
    "kentish": (51.5505, -0.1404),
    "brixton": (51.4613, -0.1156),
    "clapham": (51.4620, -0.1380),
    "stratford": (51.5416, -0.0030),
    "bow": (51.5290, -0.0200),
    "islington": (51.5362, -0.1033),
    "angel": (51.5323, -0.1058),
    "peckham": (51.4740, -0.0690),
    "croydon": (51.3762, -0.0982),
    "ealing": (51.5130, -0.3050),
    "heathrow": (51.4700, -0.4543),
    "hounslow": (51.4680, -0.3610),
    "reading": (51.4543, -0.9781),
    "soho": (51.5136, -0.1365),
    "shoreditch": (51.5260, -0.0780),
    "wembley": (51.5560, -0.2796),
    "greenwich": (51.4826, -0.0077),
}

DRIVERS = [
    # id, name, depot, vehicle, max_jobs, active
    ("D001", "Sam Okafor", "soho", "bike", 3, True),
    ("D002", "Priya Nair", "islington", "van", 3, True),
    ("D003", "Tom Reilly", "vauxhall", "van", 3, False),
    ("D004", "Ana Costa", "hackney", "van", 3, True),
    ("D005", "Lee Grant", "brixton", "van", 3, True),
    ("D007", "Marta Wójcik", "angel", "van", 3, True),
    ("D009", "Kwame Mensah", "camden", "van", 3, True),
    ("D011", "Jo Fletcher", "hackney2", "bike", 2, True),
    ("D012", "Raj Patel", "kentish", "van", 3, True),
    ("D014", "Chloe Martin", "greenwich", "bike", 3, True),
    ("D017", "Dev Sharma", "ealing", "van", 3, True),
]

SHIFTS = [
    ("D005", "2026-03-01T07:00:00Z", "2026-03-01T15:00:00Z"),
    ("D009", "2026-03-01T07:00:00Z", "2026-03-01T15:00:00Z"),
    ("D012", "2026-03-01T07:00:00Z", "2026-03-01T15:00:00Z"),
    ("D001", "2026-03-02T06:00:00Z", "2026-03-02T14:00:00Z"),
    ("D002", "2026-03-02T07:30:00Z", None),
    ("D003", "2026-03-02T07:30:00Z", None),
    ("D004", "2026-03-02T07:30:00Z", None),
    ("D007", "2026-03-02T07:30:00Z", None),
    ("D011", "2026-03-02T07:30:00Z", None),
    ("D005", "2026-03-02T08:00:00Z", None),
    ("D009", "2026-03-02T08:00:00Z", None),
    ("D012", "2026-03-02T08:00:00Z", None),
    ("D014", "2026-03-02T08:00:00Z", "2026-03-02T09:45:00Z"),
    ("D017", "2026-03-02T08:00:00Z", None),
]

# (time, "job", id, pickup, drop, size, priority) | (time, "run") | (time, "done", job) | (time, "cancel", job)
# pickup is (lat, lon); drop is a place name
EVENTS = [
    ("2026-03-01T09:00:00Z", "job", "J0950", (51.5372, -0.1449), "soho", "small", "normal"),
    ("2026-03-01T09:01:00Z", "run"),
    ("2026-03-01T09:30:00Z", "cancel", "J0950"),
    ("2026-03-01T09:31:00Z", "run"),
    ("2026-03-01T10:05:00Z", "done", "J0950"),
    ("2026-03-01T12:00:00Z", "job", "J0951", (51.4581, -0.1122), "peckham", "small", "normal"),
    ("2026-03-01T12:01:00Z", "run"),
    ("2026-03-01T12:40:00Z", "cancel", "J0951"),
    ("2026-03-01T12:41:00Z", "run"),
    ("2026-03-01T13:20:00Z", "done", "J0951"),
    # next morning
    ("2026-03-02T06:25:00Z", "job", "J1001", (51.5141, -0.1342), "vauxhall", "large", "normal"),
    ("2026-03-02T06:26:00Z", "run"),
    ("2026-03-02T07:50:00Z", "job", "J1002", (51.5360, -0.1150), "shoreditch", "small", "normal"),
    ("2026-03-02T07:52:00Z", "job", "J1003", (51.4551, -0.9702), "ealing", "small", "normal"),
    ("2026-03-02T07:55:00Z", "job", "J1004", (51.5431, -0.0498), "bow", "small", "normal"),
    ("2026-03-02T08:00:00Z", "run"),
    ("2026-03-02T08:10:00Z", "job", "J1005", (51.5468, -0.0601), "stratford", "small", "normal"),
    ("2026-03-02T08:12:00Z", "run"),
    ("2026-03-02T08:40:00Z", "job", "J1006", (51.5540, -0.0630), "islington", "small", "normal"),
    ("2026-03-02T08:41:00Z", "run"),
    ("2026-03-02T08:58:00Z", "job", "J1007", (51.5419, -0.1461), "soho", "small", "normal"),
    ("2026-03-02T08:58:30Z", "job", "J1008", (51.4633, -0.1352), "brixton", "small", "normal"),
    ("2026-03-02T09:00:00Z", "run"),
    ("2026-03-02T09:20:00Z", "done", "J1002"),
    ("2026-03-02T09:25:00Z", "job", "J1009", (51.4338, -0.5104), "hounslow", "small", "urgent"),
    ("2026-03-02T09:26:00Z", "job", "J1010", (51.4352, -0.5087), "ealing", "large", "normal"),
    ("2026-03-02T09:27:00Z", "job", "J1011", (51.4801, -0.0102), "peckham", "small", "normal"),
    ("2026-03-02T09:30:00Z", "run"),
    ("2026-03-02T09:40:00Z", "done", "J1004"),
    ("2026-03-02T09:44:00Z", "done", "J1005"),
    ("2026-03-02T09:50:00Z", "job", "J1012", (51.4870, -0.0123), "croydon", "small", "urgent"),
    ("2026-03-02T09:51:00Z", "job", "J1013", (51.3790, -0.1011), "brixton", "large", "normal"),
    ("2026-03-02T09:52:00Z", "job", "J1014", (51.5318, -0.1071), "soho", "small", "normal"),
    ("2026-03-02T10:00:00Z", "run"),
    ("2026-03-02T10:15:00Z", "done", "J1006"),
    ("2026-03-02T10:18:00Z", "done", "J1007"),
    ("2026-03-02T10:20:00Z", "cancel", "J1014"),
    ("2026-03-02T10:21:00Z", "job", "J1015", (51.5571, -0.2801), "kentish", "large", "normal"),
    ("2026-03-02T10:22:00Z", "job", "J1016", (51.5255, -0.0791), "angel", "small", "normal"),
    ("2026-03-02T10:30:00Z", "run"),
    ("2026-03-02T10:55:00Z", "done", "J1008"),
    ("2026-03-02T11:05:00Z", "done", "J1009"),
    ("2026-03-02T11:10:00Z", "job", "J1017", (51.4702, -0.3655), "heathrow", "small", "urgent"),
    ("2026-03-02T11:11:00Z", "job", "J1018", (51.5301, -0.0233), "stratford", "small", "normal"),
    ("2026-03-02T11:12:00Z", "job", "J1019", (51.5129, -0.1318), "camden", "small", "normal"),
    ("2026-03-02T11:15:00Z", "run"),
    ("2026-03-02T11:30:00Z", "done", "J1014"),
    ("2026-03-02T11:40:00Z", "done", "J1016"),
    ("2026-03-02T11:52:00Z", "job", "J1020", (51.6012, -0.0663), "hackney", "large", "normal"),
    ("2026-03-02T11:53:00Z", "job", "J1021", (51.5210, -0.0950), "islington", "small", "normal"),
    ("2026-03-02T12:00:00Z", "run"),
]


def setup():
    db.reset()
    for did, name, depot, vehicle, max_jobs, active in DRIVERS:
        lat, lon = PLACES[depot]
        db.drivers[did] = {
            "id": did, "name": name, "lat": lat, "lon": lon, "vehicle": vehicle,
            "active": active, "max_jobs": max_jobs, "last_assigned_at": None,
        }
    for did, start, end in SHIFTS:
        db.shifts.append({"driver_id": did, "start": T(start), "end": T(end) if end else None})


def play():
    setup()
    for ev in EVENTS:
        now = T(ev[0])
        kind = ev[1]
        if kind == "job":
            _, _, jid, pickup, drop, size, priority = ev
            db.jobs[jid] = {
                "id": jid,
                "pickup_lat": pickup[0], "pickup_lon": pickup[1],
                "drop_lat": PLACES[drop][0], "drop_lon": PLACES[drop][1],
                "size": size, "priority": priority, "created_at": now,
                "status": "pending", "driver_id": None, "assigned_at": None, "completed_at": None,
            }
        elif kind == "run":
            assign.assign_pending(now)
        elif kind == "done":
            assign.complete_job(ev[2], now)
        elif kind == "cancel":
            assign.driverCancelled(ev[2], now)
    return list(db.log_lines)


def main(argv):
    lines = play()
    text = "\n".join(lines) + "\n"
    if "--stdout" in argv:
        sys.stdout.write(text)
        return
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "..", "logs", "assignments-sample.log")
    with open(out, "w") as f:
        f.write(text)
    print("wrote %d lines to %s" % (len(lines), os.path.normpath(out)))


if __name__ == "__main__":
    main(sys.argv[1:])
