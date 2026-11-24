/** In-memory storage. One "lock" guards every write, like a single database transaction would.
 *
 * Node runs this code on one thread and every write path is synchronous, so the lock is a no-op.
 * withLock() is kept so the code reads like the Python version and marks the critical sections. */

export class Account {
  id: string;
  owner: string;
  currency: string;
  displayName: string;
  email: string;
  overdraftLimit: number;
  createdAt: Date;

  constructor(id: string, owner: string, currency: string, displayName: string, email: string,
              overdraftLimit: number, createdAt: Date) {
    this.id = id;
    this.owner = owner;
    this.currency = currency;
    this.displayName = displayName;
    this.email = email;
    this.overdraftLimit = overdraftLimit;
    this.createdAt = createdAt;
  }
}

export class Transfer {
  id: string;
  kind: string; // 'transfer' or 'refund'
  fromAccount: string;
  toAccount: string;
  amount: number;
  currency: string;
  reference: string;
  createdAt: Date;
  refundOf: string | null;

  constructor(id: string, kind: string, fromAccount: string, toAccount: string, amount: number, currency: string,
              reference: string, createdAt: Date, refundOf: string | null = null) {
    this.id = id;
    this.kind = kind;
    this.fromAccount = fromAccount;
    this.toAccount = toAccount;
    this.amount = amount;
    this.currency = currency;
    this.reference = reference;
    this.createdAt = createdAt;
    this.refundOf = refundOf;
  }
}

export class Entry {
  id: number;
  accountId: string;
  transferId: string;
  amount: number; // negative leaves the account, positive arrives
  createdAt: Date;

  constructor(id: number, accountId: string, transferId: string, amount: number, createdAt: Date) {
    this.id = id;
    this.accountId = accountId;
    this.transferId = transferId;
    this.amount = amount;
    this.createdAt = createdAt;
  }
}

// (fingerprint of the request body, status, response body)
export type IdempotencyRecord = [string, number, Record<string, unknown>];

export class Store {
  accounts: Map<string, Account> = new Map();
  transfers: Map<string, Transfer> = new Map();
  entries: Entry[] = [];
  entriesByAccount: Map<string, Entry[]> = new Map();
  // keyed by idempotencyKey(owner, key)
  idempotency: Map<string, IdempotencyRecord> = new Map();
  _seq: Map<string, number> = new Map();

  /** Runs fn while holding the store lock (a no-op on Node's single thread). */
  withLock<T>(fn: () => T): T {
    return fn();
  }

  nextId(prefix: string): string {
    const n = (this._seq.get(prefix) ?? 0) + 1;
    this._seq.set(prefix, n);
    return `${prefix}_${String(n).padStart(6, "0")}`;
  }

  addEntry(accountId: string, transferId: string, amount: number, at: Date): Entry {
    const entry = new Entry(this.entries.length + 1, accountId, transferId, amount, at);
    this.entries.push(entry);
    let list = this.entriesByAccount.get(accountId);
    if (list === undefined) {
      list = [];
      this.entriesByAccount.set(accountId, list);
    }
    list.push(entry);
    return entry;
  }

  balance(accountId: string): number {
    let total = 0;
    for (const e of this.entriesByAccount.get(accountId) ?? []) total += e.amount;
    return total;
  }
}

/** The idempotency map's key for (owner, Idempotency-Key): a tuple in Python. */
export function idempotencyKey(owner: string, key: string): string {
  return JSON.stringify([owner, key]);
}
