/** Transfers move money between two accounts in the same currency (double entry). */

import { get, codePoints } from "./accounts.ts";
import { Principal, requireOwnerOrAdmin } from "./auth.ts";
import { iso } from "./clock.ts";
import { TallyError } from "./errors.ts";
import { checkAmount } from "./money.ts";
import { Store, Transfer, idempotencyKey as storeKey } from "./store.ts";

/** Returns [status, response body]. Holds the store lock for the whole check-and-write. */
export function createTransfer(store: Store, principal: Principal, body: Record<string, unknown>, now: Date,
                               idempotencyKey: string | null = null): [number, Record<string, unknown>] {
  return store.withLock((): [number, Record<string, unknown>] => {
    if (idempotencyKey !== null) {
      if (!(1 <= codePoints(idempotencyKey) && codePoints(idempotencyKey) <= 255)) {
        throw new TallyError(400, "invalid_idempotency_key", "Idempotency-Key must be 1 to 255 characters");
      }
      const seen = store.idempotency.get(storeKey(principal.owner, idempotencyKey));
      if (seen !== undefined) {
        const [fingerprint, status, response] = seen;
        if (fingerprint !== _fingerprint(body)) {
          throw new TallyError(422, "idempotency_key_reused", "this key was used for a different request");
        }
        return [status, { ...response, replayed: true }];
      }
    }
    const transfer = _move(store, principal, body, now);
    const response = transferJson(transfer);
    if (idempotencyKey !== null) {
      store.idempotency.set(storeKey(principal.owner, idempotencyKey), [_fingerprint(body), 201, response]);
    }
    return [201, response];
  });
}

function _move(store: Store, principal: Principal, body: Record<string, unknown>, now: Date): Transfer {
  const amount = checkAmount(get(body, "amount"));
  const srcId = get(body, "from_account") ?? null, dstId = get(body, "to_account") ?? null;
  if (srcId === dstId) {
    throw new TallyError(400, "same_account", "from_account and to_account must differ");
  }
  const reference = get(body, "reference", "");
  if (typeof reference !== "string" || codePoints(reference) > 140) {
    throw new TallyError(400, "invalid_reference", "reference must be at most 140 characters");
  }
  const src = store.accounts.get(srcId as string), dst = store.accounts.get(dstId as string);
  if (src === undefined || dst === undefined) {
    throw new TallyError(404, "account_not_found", "both accounts must exist");
  }
  requireOwnerOrAdmin(principal, src.owner);
  if (src.currency !== dst.currency || get(body, "currency", src.currency) !== src.currency) {
    throw new TallyError(400, "currency_mismatch", "both accounts and the transfer must use one currency");
  }
  if (store.balance(src.id) - amount < -src.overdraftLimit) {
    throw new TallyError(422, "insufficient_funds", "the transfer would exceed the overdraft limit");
  }
  const transfer = new Transfer(store.nextId("tr"), "transfer", src.id, dst.id, amount, src.currency, reference, now);
  store.transfers.set(transfer.id, transfer);
  store.addEntry(src.id, transfer.id, -amount, now);
  store.addEntry(dst.id, transfer.id, amount, now);
  return transfer;
}

/** The same body in any key order gives the same fingerprint. */
function _fingerprint(body: Record<string, unknown>): string {
  return JSON.stringify(Object.keys(body).sort().map((k) => [k, body[k]]));
}

export function transferJson(t: Transfer): Record<string, unknown> {
  const out: Record<string, unknown> = {
    id: t.id,
    kind: t.kind,
    from_account: t.fromAccount,
    to_account: t.toAccount,
    amount: t.amount,
    currency: t.currency,
    reference: t.reference,
    created_at: iso(t.createdAt),
  };
  if (t.refundOf) out.refund_of = t.refundOf;
  return out;
}
