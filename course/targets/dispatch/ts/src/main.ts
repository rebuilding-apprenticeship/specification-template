// node --experimental-strip-types src/main.ts demo   - runs a small morning through assign and prints the log.
import * as db from "./db.ts";
import { assignPending, completeJob } from "./assign.ts";
import { parseTs as T } from "./logfmt.ts";

function driver(id: string, lat: number, lon: number, vehicle = "van", max_jobs = 3): void {
  db.drivers.set(id, { id, name: id, lat, lon, vehicle, active: true, max_jobs, last_assigned_at: null });
  db.shifts.push({ driver_id: id, start: T("2026-03-02T07:00:00Z"), end: null });
}

function job(id: string, plat: number, plon: number, dlat: number, dlon: number, created: string, size = "small", priority = "normal"): void {
  db.jobs.set(id, {
    id, pickup_lat: plat, pickup_lon: plon, drop_lat: dlat, drop_lon: dlon,
    size, priority, created_at: T(created),
    status: "pending", driver_id: null, assigned_at: null, completed_at: null,
  });
}

export function demo(): string[] {
  db.reset();
  driver("D017", 51.5072, -0.1276);
  driver("D021", 51.5450, -0.0553, "bike");
  driver("D030", 51.4613, -0.1156);
  job("J1001", 51.5150, -0.1400, 51.5390, -0.1426, "2026-03-02T08:50:00Z");
  job("J1002", 51.4543, -0.9781, 51.5130, -0.3050, "2026-03-02T08:51:00Z");
  job("J1003", 51.5480, -0.0700, 51.5416, -0.0030, "2026-03-02T08:52:00Z", "large");
  job("J1004", 51.4700, -0.4543, 51.4680, -0.3610, "2026-03-02T08:55:00Z", "small", "urgent");
  assignPending(T("2026-03-02T09:00:00Z"));
  completeJob("J1001", T("2026-03-02T09:40:00Z"));
  job("J1005", 51.5420, -0.1450, 51.5136, -0.1365, "2026-03-02T09:45:00Z", "large");
  assignPending(T("2026-03-02T10:00:00Z"));
  return [...db.log_lines];
}

if (import.meta.url === `file://${process.argv[1]}`) {
  if (process.argv[2] !== "demo") {
    console.log("usage: node --experimental-strip-types src/main.ts demo");
    process.exit(2);
  }
  for (const line of demo()) console.log(line);
}
