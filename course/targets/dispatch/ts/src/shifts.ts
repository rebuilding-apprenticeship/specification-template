// Shifts, and the payroll hours report.
//
// A shift is {driver_id, start, end}. end is null while the driver is still on.
import * as db from "./db.ts";

export const TZ_OFFSET = 1; // hours. same as assign CONFIG.TZ_OFFSET - keep them in step

const HOUR = 3600 * 1000;

export function onShift(driver_id: string, now: Date): boolean {
  for (const s of db.shifts) {
    if (s.driver_id !== driver_id) continue;
    if (s.start.getTime() <= now.getTime() && (s.end === null || s.end.getTime() > now.getTime())) {
      return true;
    }
  }
  return false;
}

// Hours the driver was on shift inside [start, end). A shift that is still
// going counts up to `end`.
export function hoursBetween(driver_id: string, start: Date, end: Date): number {
  let total = 0.0;
  for (const s of db.shifts) {
    if (s.driver_id !== driver_id) continue;
    const sEnd = s.end !== null ? s.end : end;
    const lo = Math.max(s.start.getTime(), start.getTime());
    const hi = Math.min(sEnd.getTime(), end.getTime());
    if (hi > lo) total += (hi - lo) / HOUR;
  }
  return total;
}

// Payroll: hours on shift during one ops day ("2026-03-02"), London time.
export function dailyHours(driver_id: string, day: string): number {
  const midnight = new Date(new Date(day + "T00:00:00Z").getTime() - TZ_OFFSET * HOUR);
  return hoursBetween(driver_id, midnight, new Date(midnight.getTime() + 24 * HOUR));
}
