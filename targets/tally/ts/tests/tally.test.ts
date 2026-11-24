import { test } from "node:test";
import assert from "node:assert/strict";
import { formatMinor } from "../src/money.ts";
import { call, makeAccount, makeApp } from "./helpers.ts";

test("format minor", () => {
  assert.equal(formatMinor(1234, "USD"), "12.34");
  assert.equal(formatMinor(1234, "JPY"), "1234");
  assert.equal(formatMinor(-5, "KWD"), "-0.005");
});

test("transfer moves money", () => {
  const app = makeApp();
  const a = makeAccount(app, { owner: "alice", balance: 1000 });
  const b = makeAccount(app, { owner: "bob" });
  const r = call(app, "POST", "/transfers", { body: { from_account: a.id, to_account: b.id, amount: 300 } });
  assert.equal(r.status, 201);
  assert.equal((call(app, "GET", `/accounts/${a.id}/balance`).body as any).balance, 700);
  assert.equal((call(app, "GET", `/accounts/${b.id}/balance`, { token: "bob-token" }).body as any).balance, 300);
});

test("insufficient funds", () => {
  const app = makeApp();
  const a = makeAccount(app, { owner: "alice", balance: 100 });
  const b = makeAccount(app, { owner: "bob" });
  const r = call(app, "POST", "/transfers", { body: { from_account: a.id, to_account: b.id, amount: 101 } });
  assert.deepEqual([r.status, (r.body as any).error.code], [422, "insufficient_funds"]);
});

test("only owner moves money", () => {
  const app = makeApp();
  const a = makeAccount(app, { owner: "alice", balance: 100 });
  const b = makeAccount(app, { owner: "bob" });
  const r = call(app, "POST", "/transfers", { token: "bob-token", body: { from_account: a.id, to_account: b.id, amount: 1 } });
  assert.equal(r.status, 403);
});

test("refund", () => {
  const app = makeApp();
  const a = makeAccount(app, { owner: "alice", balance: 100 });
  const b = makeAccount(app, { owner: "bob" });
  const t = call(app, "POST", "/transfers", { body: { from_account: a.id, to_account: b.id, amount: 60 } }).body as any;
  const r = call(app, "POST", "/refunds", { token: "bob-token", body: { transfer_id: t.id, amount: 60 } });
  assert.ok(r.status === 201 && (r.body as any).remaining === 0);
  assert.equal(call(app, "POST", "/refunds", { token: "bob-token", body: { transfer_id: t.id, amount: 1 } }).status, 422);
});

test("idempotent transfer", () => {
  const app = makeApp();
  const a = makeAccount(app, { owner: "alice", balance: 100 });
  const b = makeAccount(app, { owner: "bob" });
  const body = { from_account: a.id, to_account: b.id, amount: 10 };
  const r1 = call(app, "POST", "/transfers", { body, headers: { "Idempotency-Key": "k1" } });
  const r2 = call(app, "POST", "/transfers", { body, headers: { "Idempotency-Key": "k1" } });
  assert.ok((r1.body as any).id === (r2.body as any).id && r2.headers["Idempotent-Replayed"] === "true");
  assert.equal((call(app, "GET", `/accounts/${a.id}/balance`).body as any).balance, 90);
});

test("transactions window", () => {
  const app = makeApp();
  const a = makeAccount(app, { owner: "alice", balance: 100 });
  app.clock.advance({ days: 1 });
  const r = call(app, "GET", `/accounts/${a.id}/transactions?from=2026-03-02&to=2026-03-03`);
  assert.deepEqual((r.body as any).entries.map((e: any) => e.amount), [100]);
  assert.equal(call(app, "GET", `/accounts/${a.id}/transactions?from=2026-03-03&to=2026-03-02`).status, 400);
});

test("list accounts is own only", () => {
  const app = makeApp();
  makeAccount(app, { owner: "alice" });
  makeAccount(app, { owner: "bob" });
  const owners = new Set((call(app, "GET", "/accounts").body as any).accounts.map((a: any) => a.owner));
  assert.deepEqual(owners, new Set(["alice"]));
});
