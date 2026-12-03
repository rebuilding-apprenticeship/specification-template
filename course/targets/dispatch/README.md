# dispatch

Courier job assignment. When a delivery job comes in, dispatch picks a driver for it, tells the
driver's app, and writes a log line. If it can't find anyone, the job goes on the manual queue
and someone in ops phones round.

Assignment was written in 2019 by the logistics team. They moved on in 2021 and we (platform)
inherited it. Nobody has touched `assign.py` since; it works, and the ops dashboard depends on
its log lines, so please be careful with it.

There are two copies with the same behaviour: `py/` (Python 3.11+, standard library only) and
`ts/` (TypeScript on Node 22.6+, no npm packages). The TypeScript one was a straight port for
the driver-app team and is kept in step by hand.

## Running it

```
cd py
python -m dispatch demo                        # a small morning, prints the log
python -m pytest                               # (needs pytest)
python -m dispatch._gen_sample_log             # rebuilds ../logs/assignments-sample.log

cd ts
npm test
npm run demo
```

`logs/assignments-sample.log` is a day and a bit of traffic, replayed through the real code.
It is what the production log looks like.

## The model

- **Drivers** (`D017`) have a depot (lat/lon), a vehicle (`bike` or `van`), an `active` flag,
  `max_jobs` (3 unless set) and `last_assigned_at`. A driver's position is where they dropped
  off their last finished job, or their depot.
- **Shifts** say when a driver is working. A shift with no end is still going.
- **Jobs** (`J1001`) have a pickup and a dropoff, a size (`small`, `large`), a priority
  (`normal`, `urgent`) and a status: `pending`, `assigned`, `manual`, `done`, `cancelled`.
- **Assignment** (`assign_job(job_id, now)`): only drivers who are active, on shift, have room
  (fewer assigned jobs than `max_jobs`) and the right vehicle (large jobs need a van) are
  considered. Drivers further than 15 km from the pickup are skipped. Each remaining driver gets a
  score (distance, plus a load weighting, plus a penalty if they cancelled a job recently) and
  the lowest score gets the job. Urgent jobs look further afield if nobody is close.
- **Manual queue**: jobs nobody could take, with a reason.
- **Cancellations**: a driver dropping a job after accepting it. The job goes back to pending.
- **Notifications** go into an outbox; the driver app polls it.
- `assign_pending(now)` runs every pending job, urgent first. Cron calls it every minute.
- **Payroll** (`shifts.daily_hours`) reports hours on shift per ops day.

Everything is in memory (`db.py`). `now` is always passed in; nothing reads the clock.

## Log lines

```
2026-03-02T09:00:00Z assign job=J1001 driver=D017 score=3.4 dist=1.9 active=0
2026-03-02T09:00:00Z manual job=J1002 reason=no_driver_in_radius
```

Also `run`, `widen`, `tie`, `done`, `cancel`. Times are UTC.

## Code map

| | Python (`py/dispatch/`) | TypeScript (`ts/src/`) |
|---|---|---|
| assignment, completion, driver cancellations | `assign.py` | `assign.ts` |
| shifts, payroll hours | `shifts.py` | `shifts.ts` |
| distance (haversine, km) | `geo.py` | `geo.ts` |
| driver notifications (outbox) | `notify.py` | `notify.ts` |
| log line format | `logfmt.py` | `logfmt.ts` |
| state | `db.py` | `db.ts` |
| demo | `__main__.py` | `main.ts` |
| test fixtures | `conftest.py` | `tests/helpers.ts` |
| tests | `tests/` (pytest) | `tests/*.test.ts` (node:test) |

Tests are thin. If you change assignment, write some first.
