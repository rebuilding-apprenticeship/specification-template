/**
 * A stub of the rates service (the real one is run by the treasury team over HTTP).
 *
 * `rates.get("USD", "EUR")` returns {base, quote, rate, as_of}; rate is a decimal string with six
 * places, meaning 1 unit of base buys `rate` units of quote (in major units, not minor units).
 * Tests can make it failing: new StubRates({ fail: true }), or rates.fail = true. It is synchronous,
 * like the rest of tally; latencyMs busy-waits so tests can measure slowness.
 */
import { iso } from "./clock.ts";
import type { Clock } from "./clock.ts";

export const DEFAULT_RATES: Record<string, string> = {
  "USD/EUR": "0.920000", "EUR/USD": "1.086957", "USD/GBP": "0.790000", "GBP/USD": "1.265823",
  "USD/JPY": "151.200000", "JPY/USD": "0.006614", "USD/KWD": "0.307500", "KWD/USD": "3.252033",
  "EUR/GBP": "0.858700", "GBP/EUR": "1.164551",
};

export class RatesUnavailable extends Error {}

export interface Rate { base: string; quote: string; rate: string; as_of: string }

export class StubRates {
  rates: Record<string, string>;
  latencyMs: number;
  fail: boolean;
  clock: Clock | null;
  calls = 0;

  constructor({ rates, latencyMs = 0, fail = false, clock = null }: { rates?: Record<string, string>; latencyMs?: number; fail?: boolean; clock?: Clock | null } = {}) {
    this.rates = { ...(rates ?? DEFAULT_RATES) };
    this.latencyMs = latencyMs;
    this.fail = fail;
    this.clock = clock;
  }

  get(base: string, quote: string): Rate {
    this.calls += 1;
    if (this.latencyMs) {
      const until = Date.now() + this.latencyMs;
      while (Date.now() < until) { /* simulated network latency */ }
    }
    if (this.fail) throw new RatesUnavailable("rates service unavailable");
    const rate = this.rates[`${base}/${quote}`];
    if (rate === undefined) throw new RatesUnavailable(`no rate for ${base}/${quote}`);
    return { base, quote, rate, as_of: iso(this.clock ? this.clock.now() : new Date()) };
  }
}
