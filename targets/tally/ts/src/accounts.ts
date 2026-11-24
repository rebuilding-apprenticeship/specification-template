/** Accounts belong to an owner and hold one currency. */

import { Principal, requireOwnerOrAdmin } from "./auth.ts";
import { TallyError } from "./errors.ts";
import { checkCurrency } from "./money.ts";
import { Account, Store } from "./store.ts";

// The characters Python's str.isspace() (and so `\s` and str.strip()) treat as whitespace.
const SPACE = "\\t\\n\\x0b\\x0c\\r\\x1c-\\x1f \\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
// `\n?$` because Python's `$` also matches just before a trailing newline.
export const EMAIL = new RegExp(`^[^@${SPACE}]+@[^@${SPACE}]+\\.[^@${SPACE}]+\\n?$`);
const STRIP = new RegExp(`^[${SPACE}]+|[${SPACE}]+$`, "g");

/** body.get(key, fallback): the fallback only when the key is absent, not when it is null. */
export function get(body: Record<string, unknown>, key: string, fallback: unknown = undefined): unknown {
  return Object.hasOwn(body, key) ? body[key] : fallback;
}

/** Length in code points, as Python's len() counts a str. */
export function codePoints(s: string): number {
  let n = 0;
  for (const _ of s) n++;
  return n;
}

export function createAccount(store: Store, principal: Principal, body: Record<string, unknown>, now: Date): Account {
  const currency = checkCurrency(get(body, "currency"));
  const raw = get(body, "display_name");
  const name = typeof raw === "string" ? raw.normalize("NFC").replace(STRIP, "") : null;
  if (name === null || !(1 <= codePoints(name) && codePoints(name) <= 64)) {
    throw new TallyError(400, "invalid_display_name", "display_name must be 1 to 64 characters");
  }
  const email = get(body, "email", `${principal.owner}@example.com`);
  if (typeof email !== "string" || !EMAIL.test(email)) {
    throw new TallyError(400, "invalid_email", "email must look like name@example.com");
  }
  const owner = get(body, "owner", principal.owner);
  const overdraft = get(body, "overdraft_limit", 0);
  if (!principal.isAdmin) {
    if (owner !== principal.owner) {
      throw new TallyError(403, "forbidden", "only admins create accounts for other owners");
    }
    // Python's `overdraft != 0` treats False as 0 too
    if (!(overdraft === 0 || overdraft === false)) {
      throw new TallyError(403, "forbidden", "only admins set an overdraft limit");
    }
  }
  if (typeof overdraft !== "number" || !Number.isInteger(overdraft) || overdraft < 0) {
    throw new TallyError(400, "invalid_overdraft", "overdraft_limit must be a non-negative integer");
  }
  return store.withLock(() => {
    const account = new Account(store.nextId("acc"), owner as string, currency, name, email.toLowerCase(), overdraft, now);
    store.accounts.set(account.id, account);
    return account;
  });
}

export function getAccount(store: Store, principal: Principal, accountId: string): Account {
  const account = store.accounts.get(accountId);
  if (account === undefined) {
    throw new TallyError(404, "account_not_found", `no account ${accountId}`);
  }
  requireOwnerOrAdmin(principal, account.owner);
  return account;
}

/** The caller's own accounts, oldest first. Admins get their own too: this is not a search. */
export function listAccounts(store: Store, principal: Principal): Account[] {
  return [...store.accounts.values()].filter((a) => a.owner === principal.owner);
}

export function accountJson(account: Account): Record<string, unknown> {
  return {
    id: account.id,
    owner: account.owner,
    currency: account.currency,
    display_name: account.displayName,
    overdraft_limit: account.overdraftLimit,
  };
}
