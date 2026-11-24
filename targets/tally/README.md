# tally (specification edition)

A small wallet and ledger service. It has the same model as the `tally` you tested in the
verification track, without the database: everything is in memory, so the agent's changes run and
test in a second, on any laptop. Most SPC exercises add a feature to it.

It exists in two languages with the same behaviour: `py/` (Python 3.11+, standard library only) and
`ts/` (TypeScript on Node 22+, no npm packages). `python run.py start` copies the variant you choose into the
exercise folder, and that copy is the one you and the agent change.

## Running it

```
python run.py tally SPC-04                 # serve the exercise's copy on http://127.0.0.1:8080
python run.py test SPC-04                  # its own tests and your acceptance tests
```

```
curl -s localhost:8080/accounts -H 'Authorization: Bearer alice-token' \
  -H 'content-type: application/json' -d '{"currency":"USD","display_name":"Spending"}'
```

## The model

- **Money** is an integer number of the currency's minor units: cents for USD, EUR, GBP; yen for
  JPY (no minor units); fils for KWD (three). `1234` is 12.34 USD.
- **Accounts** belong to an owner, hold one currency, and have an `overdraft_limit` (0 unless an
  admin sets it). A balance may go down to `-overdraft_limit` and no further. Each has an `email`
  (the owner's contact address) that is stored but not returned by the API.
- **Transfers** move money between two accounts in the same currency. Each writes two ledger
  entries: `-amount` on the source, `+amount` on the destination.
- **Refunds** send some or all of a transfer back, as a transfer of kind `refund`. The total
  refunded never exceeds the original.
- **Balances** are the sum of an account's ledger entries.
- **Auth:** `Authorization: Bearer <token>`. Dev tokens: `alice-token`, `bob-token`,
  `carol-token` (role `user`), `admin-token` (owner `ops`, role `admin`). Users act on their own
  accounts; admins on any.
- **Time** comes from a clock object. Production uses the system clock; tests use a fixed clock
  they move by hand. Nothing else in tally reads the time.
- **Request log:** one JSON record per request (method, path, status, owner, ms). Support staff can
  read the log store.
- **Worker:** `run_once(app, now)` runs every background job once. Production calls it every 10
  seconds. Jobs must be safe to run twice for the same instant.

## API

Errors are `{"error": {"code": "...", "message": "..."}}`. Timestamps are UTC, to the millisecond.

| Endpoint | Who | Notes |
|---|---|---|
| `POST /accounts` `{currency, display_name, email?, owner?, overdraft_limit?}` | user (own, no overdraft); admin (anyone) | 201 `{id, owner, currency, display_name, overdraft_limit}`. 400 `invalid_currency`, `invalid_display_name`, `invalid_email`; 403 |
| `GET /accounts` | any user | the caller's own accounts, oldest first: `{accounts: [...]}`. Old mobile clients call this on every launch |
| `GET /accounts/{id}` | owner or admin | the account. 404 `account_not_found` |
| `GET /accounts/{id}/balance` | owner or admin | `{account_id, currency, balance, as_of}` |
| `GET /accounts/{id}/transactions?from&to` | owner or admin | entries with `from <= created_at < to` (default: last 30 days), oldest first, at most 500: `{account_id, from, to, entries: [{id, transfer_id, kind, amount, counterparty, reference, created_at}], truncated}`. 400 `invalid_range` |
| `POST /transfers` `{from_account, to_account, amount, currency?, reference?}` | owner of `from_account`, or admin | 201. Optional `Idempotency-Key` header: a repeat returns the first response with `Idempotent-Replayed: true`. 400 `invalid_amount`, `same_account`, `currency_mismatch`, `invalid_reference`; 403; 404; 422 `insufficient_funds`, `idempotency_key_reused` |
| `POST /refunds` `{transfer_id, amount, reason?}` | owner of the transfer's destination, or admin | 201 `{id, transfer_id, amount, currency, refunded_total, remaining, created_at}`. 404 `transfer_not_found`; 422 `refund_exceeds_transfer`, `insufficient_funds` |
| `GET /healthz` | anyone | `{ok: true}` |

## Code map

| | Python (`py/tally/`) | TypeScript (`ts/src/`) |
|---|---|---|
| routes, `App.handle`, HTTP server | `app.py` | `app.ts` |
| accounts, transfers, refunds | `accounts.py`, `transfers.py`, `refunds.py` | same names |
| balances, transactions | `ledger.py` | `ledger.ts` |
| storage (one lock for writes) | `store.py` | `store.ts` |
| money, auth, clock, errors, log | `money.py`, `auth.py`, `clock.py`, `errors.py`, `log.py` | same names |
| background jobs | `worker.py` | `worker.ts` |
| rates service stub (`app.rates`) | `rates.py`: `StubRates` | `rates.ts`: `StubRates` |
| synthetic data | `seed.py` (`python -m tally serve --seed 200000`) | `seed.ts` |
| test fixtures | `conftest.py`: `app`, `call`, `make_account` | `tests/helpers.ts`: `makeApp`, `call`, `makeAccount` |
| tests | `tests/` (pytest) | `tests/*.test.ts` (node:test) |

Your acceptance tests go in `acceptance/` (`test_*.py`, or `*.test.ts`), next to `tests/`.
