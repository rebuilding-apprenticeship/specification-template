// Job assignment.
//
// Picks a driver for a job: the nearest driver who is free, on shift and has the
// right vehicle, with a bit of weighting so one driver doesn't get everything.
//
// Logistics team, 2019. Called from the ops console ("Assign" button) and from the
// cron that runs assignPending() every minute.
import * as db from "./db.ts";
import type { Driver, Job } from "./db.ts";
import { haversine } from "./geo.ts";
import * as logfmt from "./logfmt.ts";
import { notifyDriver } from "./notify.ts";
import * as shifts from "./shifts.ts";

export const CONFIG = {
  MAX_RADIUS_KM: 15,
  TZ_OFFSET: 1, // ops are in London (BST)
  CANCEL_PENALTY: 5.0,
  LOAD_WEIGHT: 2.5, // per job the driver is already carrying
  DEFAULT_MAX_JOBS: 3,
};

// used when a driver has never been assigned anything
const NEVER = new Date("1970-01-01T00:00:00Z");
const HOUR = 3600 * 1000;

// TODO(2020-03, pk): move CONFIG into the settings service once it exists

export function activeJobs(driver_id: string): number {
  let n = 0;
  for (const j of db.jobs.values()) {
    if (j.driver_id === driver_id && j.status === "assigned") n++;
  }
  return n;
}

// Where the driver is now: the dropoff of the last job they finished, or
// their depot if they haven't finished one.
export function getPosition(driver: Driver): [number, number] {
  let last: Job | null = null;
  for (const j of db.jobs.values()) {
    if (j.driver_id !== driver.id || j.status !== "done") continue;
    if (last === null || j.completed_at!.getTime() > last.completed_at!.getTime()) last = j;
  }
  if (last === null) return [driver.lat, driver.lon];
  return [last.drop_lat, last.drop_lon];
}

export function had_recent_cancel(driver_id: string, now: Date): boolean {
  // cancellations in the last 24 hours
  const localNow = new Date(now.getTime() + CONFIG.TZ_OFFSET * HOUR); // ops are in London
  const since = new Date(localNow.getTime() - 24 * HOUR);
  for (const c of db.cancellations) {
    if (c.driver_id === driver_id && c.at.getTime() >= since.getTime()) return true;
  }
  return false;
}

function _scoreV1(dist: number, nActive: number): number {
  // original 2019 scoring, before the cancellation penalty. not called any more
  return dist * 1.2 + nActive * 3;
}

interface Cand {
  driver: Driver;
  dist: number;
  active: number;
  score: number;
  rounded?: number;
}

// Assign one job. Returns the driver id, or null if it went to the manual queue.
export function assignJob(job_id: string, now: Date): string | null {
  const job = db.jobs.get(job_id);
  if (!job) throw new Error("no such job " + job_id);
  if (job.status !== "pending") {
    // already dealt with (ops console double-click) - leave it alone
    return job.driver_id;
  }

  function isEligible(d: Driver): boolean {
    if (!d.active) return false;
    if (!shifts.onShift(d.id, now)) return false;
    if (job!.size === "large" && d.vehicle !== "van") return false;
    const maxJobs = d.max_jobs ?? CONFIG.DEFAULT_MAX_JOBS;
    if (activeJobs(d.id) >= maxJobs) return false;
    return true;
  }

  function calc_score(d: Driver, dist: number, nActive: number): number {
    let score = dist + CONFIG.LOAD_WEIGHT * nActive;
    // score = dist + nActive * 3
    if (had_recent_cancel(d.id, now)) score += CONFIG.CANCEL_PENALTY;
    return score;
  }

  function inRadius(radius: number): Cand[] {
    const found: Cand[] = [];
    for (const d of eligible) {
      const [lat, lon] = getPosition(d);
      const dist = haversine(lat, lon, job!.pickup_lat, job!.pickup_lon);
      if (dist > radius) continue;
      const n = activeJobs(d.id);
      found.push({ driver: d, dist, active: n, score: calc_score(d, dist, n) });
    }
    return found;
  }

  function pick(cands: Cand[]): Cand {
    let best: Cand | null = null;
    for (const c of cands) {
      c.rounded = logfmt.round1(c.score);
      if (best === null) {
        best = c;
        continue;
      }
      if (c.rounded < best.rounded!) {
        best = c;
      } else if (c.rounded === best.rounded) {
        // same score: give it to whoever has waited longest for a job
        const a = (c.driver.last_assigned_at ?? NEVER).getTime();
        const b = (best.driver.last_assigned_at ?? NEVER).getTime();
        if (a < b) {
          best = c;
        } else if (a === b && c.driver.id < best.driver.id) {
          best = c;
        }
      }
    }
    return best!;
  }

  const eligible: Driver[] = [];
  const all = [...db.drivers.values()].sort((x, y) => (x.id < y.id ? -1 : x.id > y.id ? 1 : 0));
  for (const d of all) {
    if (isEligible(d)) eligible.push(d);
  }

  if (eligible.length === 0) {
    to_manual(job, "no_eligible_driver", now);
    return null;
  }

  let radius = CONFIG.MAX_RADIUS_KM;
  let cands = inRadius(radius);
  if (cands.length === 0 && job.priority === "urgent") {
    radius = radius * 2;
    logfmt.log(now, "widen", { job: job.id, radius });
    cands = inRadius(radius);
  }

  if (cands.length === 0) {
    to_manual(job, "no_driver_in_radius", now);
    return null;
  }

  const best = pick(cands);

  const tied = cands.filter((c) => c.rounded === best.rounded).map((c) => c.driver.id);
  if (tied.length > 1) {
    // ops asked for this after the Hackney complaints (2019)
    logfmt.log(now, "tie", { job: job.id, score: logfmt.f1(best.score), drivers: tied.sort().join(",") });
  }

  const driver = best.driver;
  job.status = "assigned";
  job.driver_id = driver.id;
  job.assigned_at = now;
  driver.last_assigned_at = now;
  db.history.push({ job_id: job.id, driver_id: driver.id, at: now, score: best.score });
  notifyDriver(driver.id, job.id);
  logfmt.log(now, "assign", {
    job: job.id,
    driver: driver.id,
    score: logfmt.f1(best.score),
    dist: logfmt.f1(best.dist),
    active: best.active,
  });
  return driver.id;
}

export function to_manual(job: Job, reason: string, now: Date): void {
  job.status = "manual";
  job.driver_id = null;
  db.manual_queue.push({ job_id: job.id, reason, at: now });
  logfmt.log(now, "manual", { job: job.id, reason });
}

// Run every pending job through assignJob. Urgent first, then oldest.
export function assignPending(now: Date): [string, string | null][] {
  const todo = [...db.jobs.values()].filter((j) => j.status === "pending");
  todo.sort((a, b) => {
    const pa = a.priority === "urgent" ? 0 : 1;
    const pb = b.priority === "urgent" ? 0 : 1;
    if (pa !== pb) return pa - pb;
    if (a.created_at.getTime() !== b.created_at.getTime()) return a.created_at.getTime() - b.created_at.getTime();
    return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
  });
  logfmt.log(now, "run", { pending: todo.length });
  const results: [string, string | null][] = [];
  for (const j of todo) {
    results.push([j.id, assignJob(j.id, now)]);
  }
  return results;
}

export function completeJob(job_id: string, at: Date): void {
  const job = db.jobs.get(job_id);
  if (!job) throw new Error("no such job " + job_id);
  if (job.status !== "assigned") throw new Error(`job ${job_id} is ${job.status}, not assigned`);
  job.status = "done";
  job.completed_at = at;
  logfmt.log(at, "done", { job: job_id, driver: job.driver_id! });
}

// Driver dropped an assigned job. It goes back to pending for the next run.
export function driverCancelled(job_id: string, at: Date): void {
  const job = db.jobs.get(job_id);
  if (!job) throw new Error("no such job " + job_id);
  if (job.status !== "assigned") throw new Error(`job ${job_id} is ${job.status}, not assigned`);
  db.cancellations.push({ driver_id: job.driver_id!, job_id, at });
  logfmt.log(at, "cancel", { job: job_id, driver: job.driver_id! });
  job.status = "pending";
  job.driver_id = null;
  job.assigned_at = null;
}

export function stats(): Record<string, number> {
  const byStatus: Record<string, number> = {};
  for (const j of db.jobs.values()) byStatus[j.status] = (byStatus[j.status] ?? 0) + 1;
  return byStatus;
}
