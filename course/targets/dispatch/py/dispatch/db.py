"""In-memory store.

This used to be a sqlite file (dispatch.db). It was swapped for plain module-level
lists and dicts in 2019 because the nightly tests took too long. Everything that
reads or writes state imports this module and pokes at it directly.

Call reset() to start again from nothing.
"""

drivers = {}        # "D017" -> {id, name, lat, lon, vehicle, active, max_jobs, last_assigned_at}
jobs = {}           # "J1001" -> {id, pickup_lat, pickup_lon, drop_lat, drop_lon, size, priority,
                    #             created_at, status, driver_id, assigned_at, completed_at}
shifts = []         # {driver_id, start, end}   end is None while the shift is still going
cancellations = []  # {driver_id, job_id, at}   driver dropped a job after accepting it
history = []        # {job_id, driver_id, at, score}
manual_queue = []   # {job_id, reason, at}      ops pick these up by hand
outbox = []         # {driver_id, job_id}       see notify.py
log_lines = []      # everything logfmt.log() wrote


def reset():
    # clear in place - other modules hold references to these objects
    drivers.clear()
    jobs.clear()
    del shifts[:]
    del cancellations[:]
    del history[:]
    del manual_queue[:]
    del outbox[:]
    del log_lines[:]
