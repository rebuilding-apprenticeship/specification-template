/** Reading the ledger: balances and an account's transactions. */

import { iso, parseTime } from "./clock.ts";
import { TallyError } from "./errors.ts";
import { Store } from "./store.ts";

const DAY_MS = 86_400_000;

export function balanceJson(store: Store, accountId: string, currency: string, now: Date): Record<string, unknown> {
  return { account_id: accountId, currency, balance: store.balance(accountId), as_of: iso(now) };
}

/** Entries with from <= created_at < to. Default: the 30 days up to now. At most 500, oldest first. */
export function transactions(store: Store, accountId: string, query: Record<string, string>, now: Date): Record<string, unknown> {
  let start: Date, end: Date;
  try {
    start = Object.hasOwn(query, "from") ? parseTime(query.from) : new Date(now.getTime() - 30 * DAY_MS);
    end = Object.hasOwn(query, "to") ? parseTime(query.to) : new Date(now.getTime() + 1);
  } catch (e) {
    if (e instanceof RangeError) {
      throw new TallyError(400, "invalid_range", "from and to are dates or timestamps with an offset");
    }
    throw e;
  }
  if (start.getTime() >= end.getTime()) {
    throw new TallyError(400, "invalid_range", "from must be before to");
  }
  const rows: Record<string, unknown>[] = [];
  for (const e of store.entriesByAccount.get(accountId) ?? []) {
    const at = e.createdAt.getTime();
    if (start.getTime() <= at && at < end.getTime()) {
      const t = store.transfers.get(e.transferId)!;
      const counterparty = e.amount < 0 ? t.toAccount : t.fromAccount;
      rows.push({ id: e.id, transfer_id: t.id, kind: t.kind, amount: e.amount,
                  counterparty, reference: t.reference, created_at: iso(e.createdAt) });
    }
  }
  return { account_id: accountId, from: iso(start), to: iso(end), entries: rows.slice(0, 500), truncated: rows.length > 500 };
}
