/** Background work. `runOnce(app, now)` runs every job once, as if it were `now`.
 *
 * Production runs `node src/main.ts worker`, which calls runOnce every 10 seconds. Jobs must be safe to
 * run twice for the same instant: the worker can crash after doing a job and before recording it.
 */

import type { App } from "./app.ts";

export type Job = (app: App, now: Date) => void;

/** Idempotency keys are kept for 24 hours. (Keys don't record their age yet, so this is a no-op seam.) */
export function expireIdempotencyKeys(app: App, now: Date): void {
  const _cutoff = new Date(now.getTime() - 24 * 3_600_000);
}

export const JOBS: Job[] = [expireIdempotencyKeys];

export function runOnce(app: App, now: Date | null = null): void {
  const when = now ?? app.clock.now();
  for (const job of JOBS) job(app, when);
}
