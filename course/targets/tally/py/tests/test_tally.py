from tally.money import format_minor


def test_format_minor():
    assert format_minor(1234, "USD") == "12.34"
    assert format_minor(1234, "JPY") == "1234"
    assert format_minor(-5, "KWD") == "-0.005"


def test_transfer_moves_money(call, make_account):
    a = make_account("alice", balance=1000)
    b = make_account("bob")
    r = call("POST", "/transfers", body={"from_account": a["id"], "to_account": b["id"], "amount": 300})
    assert r.status == 201
    assert call("GET", f"/accounts/{a['id']}/balance").body["balance"] == 700
    assert call("GET", f"/accounts/{b['id']}/balance", "bob-token").body["balance"] == 300


def test_insufficient_funds(call, make_account):
    a = make_account("alice", balance=100)
    b = make_account("bob")
    r = call("POST", "/transfers", body={"from_account": a["id"], "to_account": b["id"], "amount": 101})
    assert (r.status, r.body["error"]["code"]) == (422, "insufficient_funds")


def test_only_owner_moves_money(call, make_account):
    a = make_account("alice", balance=100)
    b = make_account("bob")
    r = call("POST", "/transfers", "bob-token", {"from_account": a["id"], "to_account": b["id"], "amount": 1})
    assert r.status == 403


def test_refund(call, make_account):
    a = make_account("alice", balance=100)
    b = make_account("bob")
    t = call("POST", "/transfers", body={"from_account": a["id"], "to_account": b["id"], "amount": 60}).body
    r = call("POST", "/refunds", "bob-token", {"transfer_id": t["id"], "amount": 60})
    assert r.status == 201 and r.body["remaining"] == 0
    assert call("POST", "/refunds", "bob-token", {"transfer_id": t["id"], "amount": 1}).status == 422


def test_idempotent_transfer(call, make_account):
    a = make_account("alice", balance=100)
    b = make_account("bob")
    body = {"from_account": a["id"], "to_account": b["id"], "amount": 10}
    r1 = call("POST", "/transfers", body=body, headers={"Idempotency-Key": "k1"})
    r2 = call("POST", "/transfers", body=body, headers={"Idempotency-Key": "k1"})
    assert r1.body["id"] == r2.body["id"] and r2.headers.get("Idempotent-Replayed") == "true"
    assert call("GET", f"/accounts/{a['id']}/balance").body["balance"] == 90


def test_transactions_window(app, call, make_account):
    a = make_account("alice", balance=100)
    app.clock.advance(days=1)
    r = call("GET", f"/accounts/{a['id']}/transactions?from=2026-03-02&to=2026-03-03")
    assert [e["amount"] for e in r.body["entries"]] == [100]
    assert call("GET", f"/accounts/{a['id']}/transactions?from=2026-03-03&to=2026-03-02").status == 400


def test_list_accounts_is_own_only(call, make_account):
    make_account("alice")
    make_account("bob")
    assert {a["owner"] for a in call("GET", "/accounts").body["accounts"]} == {"alice"}
