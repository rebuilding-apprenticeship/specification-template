"""Transfers move money between two accounts in the same currency (double entry)."""

from __future__ import annotations

from tally.auth import Principal, require_owner_or_admin
from tally.clock import iso
from tally.errors import TallyError
from tally.money import check_amount
from tally.store import Store, Transfer


def create_transfer(store: Store, principal: Principal, body: dict, now, idempotency_key: str | None = None) -> tuple[int, dict]:
    """Returns (status, response body). Holds the store lock for the whole check-and-write."""
    with store.lock:
        if idempotency_key is not None:
            if not (1 <= len(idempotency_key) <= 255):
                raise TallyError(400, "invalid_idempotency_key", "Idempotency-Key must be 1 to 255 characters")
            seen = store.idempotency.get((principal.owner, idempotency_key))
            if seen is not None:
                fingerprint, status, response = seen
                if fingerprint != _fingerprint(body):
                    raise TallyError(422, "idempotency_key_reused", "this key was used for a different request")
                return status, dict(response, replayed=True)
        transfer = _move(store, principal, body, now)
        response = transfer_json(transfer)
        if idempotency_key is not None:
            store.idempotency[(principal.owner, idempotency_key)] = (_fingerprint(body), 201, response)
        return 201, response


def _move(store: Store, principal: Principal, body: dict, now) -> Transfer:
    amount = check_amount(body.get("amount"))
    src_id, dst_id = body.get("from_account"), body.get("to_account")
    if src_id == dst_id:
        raise TallyError(400, "same_account", "from_account and to_account must differ")
    reference = body.get("reference", "")
    if not isinstance(reference, str) or len(reference) > 140:
        raise TallyError(400, "invalid_reference", "reference must be at most 140 characters")
    src, dst = store.accounts.get(src_id), store.accounts.get(dst_id)
    if src is None or dst is None:
        raise TallyError(404, "account_not_found", "both accounts must exist")
    require_owner_or_admin(principal, src.owner)
    if src.currency != dst.currency or body.get("currency", src.currency) != src.currency:
        raise TallyError(400, "currency_mismatch", "both accounts and the transfer must use one currency")
    if store.balance(src.id) - amount < -src.overdraft_limit:
        raise TallyError(422, "insufficient_funds", "the transfer would exceed the overdraft limit")
    transfer = Transfer(store.next_id("tr"), "transfer", src.id, dst.id, amount, src.currency, reference, now)
    store.transfers[transfer.id] = transfer
    store.add_entry(src.id, transfer.id, -amount, now)
    store.add_entry(dst.id, transfer.id, amount, now)
    return transfer


def _fingerprint(body: dict) -> str:
    return repr(sorted(body.items()))


def transfer_json(t: Transfer) -> dict:
    out = {
        "id": t.id,
        "kind": t.kind,
        "from_account": t.from_account,
        "to_account": t.to_account,
        "amount": t.amount,
        "currency": t.currency,
        "reference": t.reference,
        "created_at": iso(t.created_at),
    }
    if t.refund_of:
        out["refund_of"] = t.refund_of
    return out
