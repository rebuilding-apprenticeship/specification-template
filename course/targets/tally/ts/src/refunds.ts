/** Refunds send some or all of a transfer back. They are transfers too (kind 'refund'). */

import { get } from "./accounts.ts";
import { Principal, requireOwnerOrAdmin } from "./auth.ts";
import { iso } from "./clock.ts";
import { TallyError } from "./errors.ts";
import { checkAmount } from "./money.ts";
import { Store, Transfer } from "./store.ts";

export function refundedTotal(store: Store, transferId: string): number {
  let total = 0;
  for (const t of store.transfers.values()) if (t.refundOf === transferId) total += t.amount;
  return total;
}

/** Python's str() for a JSON value, so a non-string reason is kept the way Python keeps it. */
function pyStr(value: unknown): string {
  if (typeof value === "string") return value;
  if (value === null) return "None";
  if (value === true) return "True";
  if (value === false) return "False";
  return JSON.stringify(value);
}

export function createRefund(store: Store, principal: Principal, body: Record<string, unknown>, now: Date): Record<string, unknown> {
  return store.withLock(() => {
    const original = store.transfers.get(get(body, "transfer_id") as string);
    if (original === undefined || original.kind !== "transfer") {
      throw new TallyError(404, "transfer_not_found", "no such transfer");
    }
    const payee = store.accounts.get(original.toAccount)!;
    requireOwnerOrAdmin(principal, payee.owner);
    const amount = checkAmount(get(body, "amount"));
    const already = refundedTotal(store, original.id);
    if (already + amount > original.amount) {
      throw new TallyError(422, "refund_exceeds_transfer", `only ${original.amount - already} left to refund`);
    }
    if (store.balance(payee.id) - amount < -payee.overdraftLimit) {
      throw new TallyError(422, "insufficient_funds", "the payee cannot cover this refund");
    }
    const reason = Array.from(pyStr(get(body, "reason", ""))).slice(0, 140).join("");
    const refund = new Transfer(store.nextId("tr"), "refund", payee.id, original.fromAccount, amount,
                                original.currency, reason, now, original.id);
    store.transfers.set(refund.id, refund);
    store.addEntry(payee.id, refund.id, -amount, now);
    store.addEntry(original.fromAccount, refund.id, amount, now);
    const total = already + amount;
    return { id: refund.id, transfer_id: original.id, amount, currency: refund.currency,
             refunded_total: total, remaining: original.amount - total, created_at: iso(now) };
  });
}
