/** Deterministic test data: `seed(app, 200_000)` creates that many accounts quickly. */

import type { App } from "./app.ts";
import { Account } from "./store.ts";

const FIRST = ["Ada", "Ben", "Chen", "Dara", "Eve", "Femi", "Gita", "Hugo", "Ines", "Jon", "Kemi", "Liam", "Mia", "Noor", "Omar", "Pia"];
const LAST = ["Okafor", "Smith", "Nguyen", "García", "Kowalski", "Haddad", "Ito", "Brown", "Singh", "Müller", "Rossi", "Silva"];

/** mulberry32: a tiny seeded PRNG returning floats in [0, 1). */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function seed(app: App, accounts = 1000, rngSeed = 7): void {
  const rng = mulberry32(rngSeed);
  const choice = <T>(xs: T[]): T => xs[Math.floor(rng() * xs.length)];
  const now = app.clock.now();
  app.store.withLock(() => {
    for (let i = 0; i < accounts; i++) {
      const first = choice(FIRST), last = choice(LAST);
      const owner = `u${String(i).padStart(7, "0")}`;
      const acc = new Account(app.store.nextId("acc"), owner, choice(["USD", "EUR", "GBP"]), `${first} ${last}`,
                              `${first.toLowerCase()}.${last.toLowerCase()}${i}@example.com`, 0, now);
      app.store.accounts.set(acc.id, acc);
    }
  });
}
