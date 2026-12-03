// In-memory store.
//
// This used to be a sqlite file (dispatch.db). It was swapped for plain module-level
// maps and arrays in 2019 because the nightly tests took too long. Everything that
// reads or writes state imports this module and pokes at it directly.
//
// Call reset() to start again from nothing.

export interface Driver {
  id: string;
  name: string;
  lat: number;
  lon: number;
  vehicle: string; // "bike" | "van"
  active: boolean;
  max_jobs?: number;
  last_assigned_at: Date | null;
}

export interface Job {
  id: string;
  pickup_lat: number;
  pickup_lon: number;
  drop_lat: number;
  drop_lon: number;
  size: string; // "small" | "large"
  priority: string; // "normal" | "urgent"
  created_at: Date;
  status: string; // pending | assigned | manual | done | cancelled
  driver_id: string | null;
  assigned_at: Date | null;
  completed_at: Date | null;
}

export interface Shift {
  driver_id: string;
  start: Date;
  end: Date | null; // null while the shift is still going
}

export interface Cancellation {
  driver_id: string;
  job_id: string | null;
  at: Date;
}

export const drivers = new Map<string, Driver>();
export const jobs = new Map<string, Job>();
export const shifts: Shift[] = [];
export const cancellations: Cancellation[] = []; // driver dropped a job after accepting it
export const history: { job_id: string; driver_id: string; at: Date; score: number }[] = [];
export const manual_queue: { job_id: string; reason: string; at: Date }[] = []; // ops pick these up by hand
export const outbox: { driver_id: string; job_id: string }[] = []; // see notify.ts
export const log_lines: string[] = []; // everything logfmt.log() wrote

export function reset(): void {
  // clear in place - other modules hold references to these objects
  drivers.clear();
  jobs.clear();
  shifts.length = 0;
  cancellations.length = 0;
  history.length = 0;
  manual_queue.length = 0;
  outbox.length = 0;
  log_lines.length = 0;
}
