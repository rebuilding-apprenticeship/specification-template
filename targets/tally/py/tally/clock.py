"""Time. Everything in tally asks a Clock for the time, so tests can control it."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class FixedClock:
    """A clock that only moves when told to. Times are timezone-aware UTC."""

    def __init__(self, start: datetime | str = "2026-03-02T09:00:00Z"):
        self._now = parse_time(start) if isinstance(start, str) else start.astimezone(timezone.utc)

    def now(self) -> datetime:
        return self._now

    def set(self, when: datetime | str) -> None:
        self._now = parse_time(when) if isinstance(when, str) else when.astimezone(timezone.utc)

    def advance(self, **delta: float) -> datetime:
        self._now = self._now + timedelta(**delta)
        return self._now


def parse_time(text: str) -> datetime:
    """ISO 8601 with an offset or Z. A bare date means midnight UTC."""
    t = text.strip()
    if len(t) == 10:
        t += "T00:00:00+00:00"
    t = t.replace("Z", "+00:00")
    value = datetime.fromisoformat(t)
    if value.tzinfo is None:
        raise ValueError("timestamp needs an offset")
    return value.astimezone(timezone.utc)


def iso(value: datetime) -> str:
    """UTC, millisecond precision: 2026-03-02T09:00:00.000Z"""
    v = value.astimezone(timezone.utc)
    return v.strftime("%Y-%m-%dT%H:%M:%S.") + f"{v.microsecond // 1000:03d}Z"
