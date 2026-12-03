// Test helpers. The db is module-level: call resetDb() in beforeEach.
//
// Times may be Dates or "2026-03-02T09:00:00Z" strings.
//
//   resetDb()
//   at("2026-03-02T09:00:00Z") -> Date
//   addDriver({ id, lat, lon, vehicle = "van", max_jobs = 3, active = true, last_assigned_at = null, name? }) -> Driver
//   addShift({ driver_id, start, end = null }) -> Shift
//   addJob({ id, pickup_lat, pickup_lon, drop_lat, drop_lon, size = "small", priority = "normal",
//            created_at = "2026-03-02T08:00:00Z", status = "pending", driver_id = null }) -> Job
//   addCancellation({ driver_id, at, job_id = null }) -> Cancellation
//   completeJob(job_id, at)   (the job must be assigned; its dropoff becomes the driver's position)
import * as db from "../src/db.ts";
import type { Cancellation, Driver, Job, Shift } from "../src/db.ts";
import * as assign from "../src/assign.ts";

type When = Date | string;

function t(v: When): Date {
  return v instanceof Date ? v : new Date(v);
}

export function resetDb(): void {
  db.reset();
}

export function at(s: string): Date {
  return t(s);
}

export function addDriver(o: {
  id: string; lat: number; lon: number; vehicle?: string; max_jobs?: number;
  active?: boolean; last_assigned_at?: When | null; name?: string;
}): Driver {
  const d: Driver = {
    id: o.id, name: o.name ?? o.id, lat: o.lat, lon: o.lon, vehicle: o.vehicle ?? "van",
    active: o.active ?? true, max_jobs: o.max_jobs ?? 3,
    last_assigned_at: o.last_assigned_at == null ? null : t(o.last_assigned_at),
  };
  db.drivers.set(d.id, d);
  return d;
}

export function addShift(o: { driver_id: string; start: When; end?: When | null }): Shift {
  const s: Shift = { driver_id: o.driver_id, start: t(o.start), end: o.end == null ? null : t(o.end) };
  db.shifts.push(s);
  return s;
}

export function addJob(o: {
  id: string; pickup_lat: number; pickup_lon: number; drop_lat: number; drop_lon: number;
  size?: string; priority?: string; created_at?: When; status?: string; driver_id?: string | null;
}): Job {
  const j: Job = {
    id: o.id, pickup_lat: o.pickup_lat, pickup_lon: o.pickup_lon, drop_lat: o.drop_lat, drop_lon: o.drop_lon,
    size: o.size ?? "small", priority: o.priority ?? "normal", created_at: t(o.created_at ?? "2026-03-02T08:00:00Z"),
    status: o.status ?? "pending", driver_id: o.driver_id ?? null, assigned_at: null, completed_at: null,
  };
  db.jobs.set(j.id, j);
  return j;
}

export function addCancellation(o: { driver_id: string; at: When; job_id?: string | null }): Cancellation {
  const c: Cancellation = { driver_id: o.driver_id, job_id: o.job_id ?? null, at: t(o.at) };
  db.cancellations.push(c);
  return c;
}

export function completeJob(job_id: string, when: When): void {
  assign.completeJob(job_id, t(when));
}
