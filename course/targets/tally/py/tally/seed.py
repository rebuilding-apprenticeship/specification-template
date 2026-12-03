"""Deterministic test data: `seed(app, accounts=200_000)` creates that many accounts quickly."""

from __future__ import annotations

import random

from tally.store import Account

FIRST = ["Ada", "Ben", "Chen", "Dara", "Eve", "Femi", "Gita", "Hugo", "Ines", "Jon", "Kemi", "Liam", "Mia", "Noor", "Omar", "Pia"]
LAST = ["Okafor", "Smith", "Nguyen", "García", "Kowalski", "Haddad", "Ito", "Brown", "Singh", "Müller", "Rossi", "Silva"]


def seed(app, accounts: int = 1000, rng_seed: int = 7) -> None:
    rng = random.Random(rng_seed)
    now = app.clock.now()
    with app.store.lock:
        for i in range(accounts):
            first, last = rng.choice(FIRST), rng.choice(LAST)
            owner = f"u{i:07d}"
            acc = Account(app.store.next_id("acc"), owner, rng.choice(["USD", "EUR", "GBP"]), f"{first} {last}",
                          f"{first.lower()}.{last.lower()}{i}@example.com", 0, now)
            app.store.accounts[acc.id] = acc
