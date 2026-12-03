/** Time. Everything in tally asks a Clock for the time, so tests can control it. */

export interface Clock {
  now(): Date;
}

export class SystemClock implements Clock {
  now(): Date {
    return new Date();
  }
}

export interface Delta {
  weeks?: number;
  days?: number;
  hours?: number;
  minutes?: number;
  seconds?: number;
  milliseconds?: number;
  microseconds?: number;
}

/** A clock that only moves when told to. Times are UTC instants (JS Dates). */
export class FixedClock implements Clock {
  _now: Date;

  constructor(start: Date | string = "2026-03-02T09:00:00Z") {
    this._now = typeof start === "string" ? parseTime(start) : new Date(start.getTime());
  }

  now(): Date {
    return this._now;
  }

  set(when: Date | string): void {
    this._now = typeof when === "string" ? parseTime(when) : new Date(when.getTime());
  }

  advance(delta: Delta = {}): Date {
    this._now = new Date(this._now.getTime() + deltaMs(delta));
    return this._now;
  }
}

/** A timedelta-like object as milliseconds. */
export function deltaMs(d: Delta): number {
  return (
    (d.weeks ?? 0) * 604_800_000 +
    (d.days ?? 0) * 86_400_000 +
    (d.hours ?? 0) * 3_600_000 +
    (d.minutes ?? 0) * 60_000 +
    (d.seconds ?? 0) * 1000 +
    (d.milliseconds ?? 0) +
    (d.microseconds ?? 0) / 1000
  );
}

// date, optional time (separated by 'T' or a space), then a required offset.
// Covers the ISO 8601 forms Python's datetime.fromisoformat accepts in practice.
const ISO = new RegExp(
  "^(\\d{4})-?(\\d{2})-?(\\d{2})" +
    "(?:[T ](\\d{2})(?::?(\\d{2})(?::?(\\d{2})(?:[.,](\\d{1,9}))?)?)?)?" +
    "(?:([+-])(\\d{2})(?::?(\\d{2})(?::?(\\d{2})(?:\\.(\\d{1,6}))?)?)?)?$",
);

/** ISO 8601 with an offset or Z. A bare date means midnight UTC. Throws RangeError if invalid. */
export function parseTime(text: string): Date {
  let t = text.trim();
  if (t.length === 10) t += "T00:00:00+00:00";
  t = t.replaceAll("Z", "+00:00");
  const m = ISO.exec(t);
  if (m === null) throw new RangeError(`Invalid isoformat string: '${text}'`);
  const [, y, mo, d, h = "0", mi = "0", s = "0", frac = "", sign, oh, om = "0", os = "0"] = m;
  if (sign === undefined) throw new RangeError("timestamp needs an offset");
  const year = Number(y), month = Number(mo), day = Number(d);
  const hour = Number(h), minute = Number(mi), second = Number(s);
  const ms = Math.floor(Number((frac + "000").slice(0, 3)));
  const offset = (sign === "-" ? -1 : 1) * (Number(oh) * 3_600_000 + Number(om) * 60_000 + Number(os) * 1000);
  const local = Date.UTC(year, month - 1, day, hour, minute, second, ms);
  const check = new Date(local);
  // Date.UTC rolls 2026-02-30 over to March; Python rejects it, so do we.
  if (
    year < 1 || check.getUTCFullYear() !== year || check.getUTCMonth() !== month - 1 || check.getUTCDate() !== day ||
    hour > 23 || minute > 59 || second > 59 || Number(oh) > 23 || Number(om) > 59 || Number(os) > 59
  ) {
    throw new RangeError(`Invalid isoformat string: '${text}'`);
  }
  return new Date(local - offset);
}

/** UTC, millisecond precision: 2026-03-02T09:00:00.000Z */
export function iso(value: Date): string {
  return value.toISOString();
}
