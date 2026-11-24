"""In-memory storage. One lock guards every write, like a single database transaction would."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Account:
    id: str
    owner: str
    currency: str
    display_name: str
    email: str
    overdraft_limit: int
    created_at: datetime


@dataclass
class Transfer:
    id: str
    kind: str  # 'transfer' or 'refund'
    from_account: str
    to_account: str
    amount: int
    currency: str
    reference: str
    created_at: datetime
    refund_of: str | None = None


@dataclass
class Entry:
    id: int
    account_id: str
    transfer_id: str
    amount: int  # negative leaves the account, positive arrives
    created_at: datetime


@dataclass
class Store:
    accounts: dict[str, Account] = field(default_factory=dict)
    transfers: dict[str, Transfer] = field(default_factory=dict)
    entries: list[Entry] = field(default_factory=list)
    entries_by_account: dict[str, list[Entry]] = field(default_factory=dict)
    idempotency: dict[tuple[str, str], tuple[str, int, dict]] = field(default_factory=dict)
    lock: threading.RLock = field(default_factory=threading.RLock)
    _seq: dict[str, int] = field(default_factory=dict)

    def next_id(self, prefix: str) -> str:
        n = self._seq.get(prefix, 0) + 1
        self._seq[prefix] = n
        return f"{prefix}_{n:06d}"

    def add_entry(self, account_id: str, transfer_id: str, amount: int, at: datetime) -> Entry:
        entry = Entry(len(self.entries) + 1, account_id, transfer_id, amount, at)
        self.entries.append(entry)
        self.entries_by_account.setdefault(account_id, []).append(entry)
        return entry

    def balance(self, account_id: str) -> int:
        return sum(e.amount for e in self.entries_by_account.get(account_id, []))
