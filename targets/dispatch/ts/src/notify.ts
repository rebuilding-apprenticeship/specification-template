// Tell a driver they have a new job.
//
// There is no push. The driver app polls GET /driver/jobs/new every 30 seconds and
// drains whatever is in the outbox for that driver. (Push via the old SMS gateway
// was switched off in 2020.)
import * as db from "./db.ts";

export const POLL_SECONDS = 30;

export function notifyDriver(driver_id: string, job_id: string): void {
  db.outbox.push({ driver_id, job_id });
}

// What the app would get on its next poll. Drains the outbox for that driver.
export function pendingFor(driver_id: string): string[] {
  const mine = db.outbox.filter((m) => m.driver_id === driver_id);
  const rest = db.outbox.filter((m) => m.driver_id !== driver_id);
  db.outbox.length = 0;
  db.outbox.push(...rest);
  return mine.map((m) => m.job_id);
}
