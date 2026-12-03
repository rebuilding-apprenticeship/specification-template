import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import * as db from "../src/db.ts";
import { assignJob } from "../src/assign.ts";
import { haversine } from "../src/geo.ts";
import { addDriver, addJob, addShift, at, resetDb } from "./helpers.ts";

beforeEach(resetDb);

test("haversine", () => {
  // Trafalgar Square to Tower Bridge, roughly
  const d = haversine(51.5080, -0.1281, 51.5055, -0.0754);
  assert.ok(d > 3.4 && d < 3.8);
});

test("nearest driver gets it", () => {
  addDriver({ id: "D001", lat: 51.50, lon: -0.12 });
  addDriver({ id: "D002", lat: 51.55, lon: -0.12 });
  addShift({ driver_id: "D001", start: "2026-03-02T07:00:00Z" });
  addShift({ driver_id: "D002", start: "2026-03-02T07:00:00Z" });
  addJob({ id: "J1001", pickup_lat: 51.501, pickup_lon: -0.121, drop_lat: 51.52, drop_lon: -0.10 });
  assert.equal(assignJob("J1001", at("2026-03-02T09:00:00Z")), "D001");
  assert.equal(db.jobs.get("J1001")!.status, "assigned");
  assert.deepEqual(db.outbox, [{ driver_id: "D001", job_id: "J1001" }]);
});

test("nobody on shift", () => {
  addDriver({ id: "D001", lat: 51.50, lon: -0.12 });
  addJob({ id: "J1001", pickup_lat: 51.501, pickup_lon: -0.121, drop_lat: 51.52, drop_lon: -0.10 });
  assert.equal(assignJob("J1001", at("2026-03-02T09:00:00Z")), null);
  assert.equal(db.manual_queue[0].reason, "no_eligible_driver");
});
