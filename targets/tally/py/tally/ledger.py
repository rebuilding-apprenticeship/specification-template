"""Reading the ledger: balances and an account's transactions."""

from __future__ import annotations

from datetime import datetime, timedelta

from tally.clock import iso, parse_time
from tally.errors import TallyError
from tally.store import Store


def balance_json(store: Store, account_id: str, currency: str, now: datetime) -> dict:
    return {"account_id": account_id, "currency": currency, "balance": store.balance(account_id), "as_of": iso(now)}


def transactions(store: Store, account_id: str, query: dict[str, str], now: datetime) -> dict:
    """Entries with from <= created_at < to. Default: the 30 days up to now. At most 500, oldest first."""
    try:
        start = parse_time(query["from"]) if "from" in query else now - timedelta(days=30)
        end = parse_time(query["to"]) if "to" in query else now + timedelta(milliseconds=1)
    except ValueError:
        raise TallyError(400, "invalid_range", "from and to are dates or timestamps with an offset")
    if start >= end:
        raise TallyError(400, "invalid_range", "from must be before to")
    rows = []
    for e in store.entries_by_account.get(account_id, []):
        if start <= e.created_at < end:
            t = store.transfers[e.transfer_id]
            counterparty = t.to_account if e.amount < 0 else t.from_account
            rows.append({"id": e.id, "transfer_id": t.id, "kind": t.kind, "amount": e.amount,
                         "counterparty": counterparty, "reference": t.reference, "created_at": iso(e.created_at)})
    return {"account_id": account_id, "from": iso(start), "to": iso(end), "entries": rows[:500], "truncated": len(rows) > 500}
