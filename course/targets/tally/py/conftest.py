"""Fixtures for tally's tests and for your acceptance tests.

  app           a fresh App with a FixedClock at 2026-03-02T09:00:00Z (app.clock.advance(hours=1) moves it)
  call          call(method, path, token="alice-token", body=None, headers=None) -> Response
  make_account  make_account(owner="alice", currency="USD", balance=0, **fields) -> account dict
"""

from __future__ import annotations

import pytest

from tally.app import App
from tally.clock import FixedClock

TOKENS = {"alice": "alice-token", "bob": "bob-token", "carol": "carol-token", "ops": "admin-token"}


@pytest.fixture
def app():
    return App(clock=FixedClock("2026-03-02T09:00:00Z"))


@pytest.fixture
def call(app):
    def _call(method, path, token="alice-token", body=None, headers=None):
        h = {"Authorization": f"Bearer {token}"} if token else {}
        h.update(headers or {})
        return app.handle(method, path, h, body)
    return _call


@pytest.fixture
def make_account(app, call):
    """Creates an account (as admin) and, if balance > 0, funds it from a treasury account."""
    treasuries: dict[str, str] = {}

    def _make(owner="alice", currency="USD", balance=0, **fields):
        r = call("POST", "/accounts", "admin-token", {"currency": currency, "display_name": fields.pop("display_name", f"{owner} {currency}"), "owner": owner, **fields})
        assert r.status == 201, r.body
        if balance:
            if currency not in treasuries:
                t = call("POST", "/accounts", "admin-token", {"currency": currency, "display_name": "Treasury", "owner": "ops", "overdraft_limit": 10**15})
                treasuries[currency] = t.body["id"]
            f = call("POST", "/transfers", "admin-token", {"from_account": treasuries[currency], "to_account": r.body["id"], "amount": balance, "reference": "funding"})
            assert f.status == 201, f.body
        return r.body
    return _make
