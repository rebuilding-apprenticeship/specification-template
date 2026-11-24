/** Money is always an integer number of the currency's minor units. */

import { TallyError } from "./errors.ts";

// ISO 4217 code -> number of minor-unit digits
export const CURRENCIES: Record<string, number> = { USD: 2, EUR: 2, GBP: 2, JPY: 0, KWD: 3 };

export function checkCurrency(code: unknown): string {
  if (typeof code !== "string" || !Object.hasOwn(CURRENCIES, code)) {
    const codes = Object.keys(CURRENCIES).sort().map((c) => `'${c}'`).join(", ");
    throw new TallyError(400, "invalid_currency", `currency must be one of [${codes}]`);
  }
  return code;
}

export function checkAmount(amount: unknown): number {
  // only whole JSON numbers: true, "5" and 1.5 are not amounts
  if (typeof amount !== "number" || !Number.isInteger(amount) || amount <= 0) {
    throw new TallyError(400, "invalid_amount", "amount must be a positive integer number of minor units");
  }
  return amount;
}

/** 1234 USD -> '12.34'; 1234 JPY -> '1234'; -5 USD -> '-0.05'. */
export function formatMinor(amount: number, currency: string): string {
  const digits = CURRENCIES[currency];
  if (digits === undefined) throw new Error(`unknown currency ${currency}`);
  if (digits === 0) return String(amount);
  const sign = amount < 0 ? "-" : "";
  const unit = 10 ** digits;
  const whole = Math.floor(Math.abs(amount) / unit);
  const frac = Math.abs(amount) % unit;
  return `${sign}${whole}.${String(frac).padStart(digits, "0")}`;
}
