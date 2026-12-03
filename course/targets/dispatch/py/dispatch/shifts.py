"""Shifts, and the payroll hours report.

A shift is {driver_id, start, end}. end is None while the driver is still on.
"""
from datetime import datetime, timedelta, timezone

from dispatch import db

TZ_OFFSET = 1  # hours. same as assign.CONFIG["TZ_OFFSET"] - keep them in step


def on_shift(driver_id, now):
    for s in db.shifts:
        if s["driver_id"] != driver_id:
            continue
        if s["start"] <= now and (s["end"] is None or s["end"] > now):
            return True
    return False


def hours_between(driver_id, start, end):
    """Hours the driver was on shift inside [start, end). A shift that is still
    going counts up to `end`."""
    total = 0.0
    for s in db.shifts:
        if s["driver_id"] != driver_id:
            continue
        s_end = s["end"] if s["end"] is not None else end
        lo = max(s["start"], start)
        hi = min(s_end, end)
        if hi > lo:
            total += (hi - lo).total_seconds() / 3600.0
    return total


def daily_hours(driver_id, day):
    """Payroll: hours on shift during one ops day (a datetime.date), London time."""
    midnight = datetime(day.year, day.month, day.day, tzinfo=timezone.utc) - timedelta(hours=TZ_OFFSET)
    return hours_between(driver_id, midnight, midnight + timedelta(hours=24))
