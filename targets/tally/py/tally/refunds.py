"""Refunds send some or all of a transfer back. They are transfers too (kind 'refund')."""

from __future__ import annotations

from tally.auth import Principal, require_owner_or_admin
from tally.clock import iso
from tally.errors import TallyError
from tally.money import check_amount
from tally.store import Store, Transfer


def refunded_total(store: Store, transfer_id: str) -> int:
    return sum(t.amount for t in store.transfers.values() if t.refund_of == transfer_id)


def create_refund(store: Store, principal: Principal, body: dict, now) -> dict:
    with store.lock:
        original = store.transfers.get(body.get("transfer_id"))
        if original is None or original.kind != "transfer":
            raise TallyError(404, "transfer_not_found", "no such transfer")
        payee = store.accounts[original.to_account]
        require_owner_or_admin(principal, payee.owner)
        amount = check_amount(body.get("amount"))
        already = refunded_total(store, original.id)
        if already + amount > original.amount:
            raise TallyError(422, "refund_exceeds_transfer", f"only {original.amount - already} left to refund")
        if store.balance(payee.id) - amount < -payee.overdraft_limit:
            raise TallyError(422, "insufficient_funds", "the payee cannot cover this refund")
        refund = Transfer(store.next_id("tr"), "refund", payee.id, original.from_account, amount,
                          original.currency, str(body.get("reason", ""))[:140], now, refund_of=original.id)
        store.transfers[refund.id] = refund
        store.add_entry(payee.id, refund.id, -amount, now)
        store.add_entry(original.from_account, refund.id, amount, now)
        total = already + amount
        return {"id": refund.id, "transfer_id": original.id, "amount": amount, "currency": refund.currency,
                "refunded_total": total, "remaining": original.amount - total, "created_at": iso(now)}
