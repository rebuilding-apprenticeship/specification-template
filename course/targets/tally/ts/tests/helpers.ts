/** Helpers for tally's tests and for your acceptance tests.
 *
 *   makeApp()      a fresh App with a FixedClock at 2026-03-02T09:00:00Z ((app.clock as FixedClock).advance({hours: 1}) moves it)
 *   call           call(app, method, path, {token = "alice-token", body, headers}) -> Response
 *   makeAccount    makeAccount(app, {owner = "alice", currency = "USD", balance = 0, ...fields}) -> account object
 */

import assert from "node:assert/strict";
import { App, Response } from "../src/app.ts";
import { FixedClock } from "../src/clock.ts";

export const TOKENS: Record<string, string> = { alice: "alice-token", bob: "bob-token", carol: "carol-token", ops: "admin-token" };

/** An App whose clock is a FixedClock, typed so tests can move it. */
export type TestApp = App & { clock: FixedClock };

export function makeApp(): TestApp {
  return new App({ clock: new FixedClock("2026-03-02T09:00:00Z") }) as TestApp;
}

export interface CallOptions {
  token?: string | null;
  body?: unknown;
  headers?: Record<string, string>;
}

export function call(app: App, method: string, path: string, { token = "alice-token", body = null, headers = {} }: CallOptions = {}): Response {
  const h: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
  Object.assign(h, headers);
  return app.handle(method, path, h, body);
}

// one treasury account per app per currency, funded by its overdraft
const treasuries = new WeakMap<App, Map<string, string>>();

/** Creates an account (as admin) and, if balance > 0, funds it from a treasury account. */
export function makeAccount(
  app: App,
  { owner = "alice", currency = "USD", balance = 0, ...fields }: { owner?: string; currency?: string; balance?: number; [k: string]: unknown } = {},
): Record<string, any> {
  const { display_name = `${owner} ${currency}`, ...rest } = fields;
  const r = call(app, "POST", "/accounts", { token: "admin-token", body: { currency, display_name, owner, ...rest } });
  assert.equal(r.status, 201, JSON.stringify(r.body));
  const body = r.body as Record<string, any>;
  if (balance) {
    let mine = treasuries.get(app);
    if (mine === undefined) {
      mine = new Map();
      treasuries.set(app, mine);
    }
    if (!mine.has(currency)) {
      const t = call(app, "POST", "/accounts", { token: "admin-token",
        body: { currency, display_name: "Treasury", owner: "ops", overdraft_limit: 10 ** 15 } });
      mine.set(currency, (t.body as Record<string, any>).id);
    }
    const f = call(app, "POST", "/transfers", { token: "admin-token",
      body: { from_account: mine.get(currency), to_account: body.id, amount: balance, reference: "funding" } });
    assert.equal(f.status, 201, JSON.stringify(f.body));
  }
  return body;
}
