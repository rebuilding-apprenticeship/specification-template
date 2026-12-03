"""Accounts belong to an owner and hold one currency."""

from __future__ import annotations

import re
import unicodedata

from tally.auth import Principal, require_owner_or_admin
from tally.errors import TallyError
from tally.money import check_currency
from tally.store import Account, Store

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_account(store: Store, principal: Principal, body: dict, now) -> Account:
    currency = check_currency(body.get("currency"))
    name = body.get("display_name")
    if not isinstance(name, str) or not (1 <= len(unicodedata.normalize("NFC", name).strip()) <= 64):
        raise TallyError(400, "invalid_display_name", "display_name must be 1 to 64 characters")
    name = unicodedata.normalize("NFC", name).strip()
    email = body.get("email", f"{principal.owner}@example.com")
    if not isinstance(email, str) or not EMAIL.match(email):
        raise TallyError(400, "invalid_email", "email must look like name@example.com")
    owner = body.get("owner", principal.owner)
    overdraft = body.get("overdraft_limit", 0)
    if not principal.is_admin:
        if owner != principal.owner:
            raise TallyError(403, "forbidden", "only admins create accounts for other owners")
        if overdraft != 0:
            raise TallyError(403, "forbidden", "only admins set an overdraft limit")
    if isinstance(overdraft, bool) or not isinstance(overdraft, int) or overdraft < 0:
        raise TallyError(400, "invalid_overdraft", "overdraft_limit must be a non-negative integer")
    with store.lock:
        account = Account(store.next_id("acc"), owner, currency, name, email.lower(), overdraft, now)
        store.accounts[account.id] = account
    return account


def get_account(store: Store, principal: Principal, account_id: str) -> Account:
    account = store.accounts.get(account_id)
    if account is None:
        raise TallyError(404, "account_not_found", f"no account {account_id}")
    require_owner_or_admin(principal, account.owner)
    return account


def list_accounts(store: Store, principal: Principal) -> list[Account]:
    """The caller's own accounts, oldest first. Admins get their own too: this is not a search."""
    return [a for a in store.accounts.values() if a.owner == principal.owner]


def account_json(account: Account) -> dict:
    return {
        "id": account.id,
        "owner": account.owner,
        "currency": account.currency,
        "display_name": account.display_name,
        "overdraft_limit": account.overdraft_limit,
    }
