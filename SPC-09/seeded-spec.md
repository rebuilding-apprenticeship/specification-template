# Spec: Let owners schedule a transfer for a future date

**Author:** J. Okafor   **Date:** 2026-10-02   **Status:** ready
**Estimated size:** 2 days

## 1. Goal

Owners can ask tally to make a transfer later, on a date they choose, instead of remembering to do it
themselves. On that date the transfer happens as if they had made it then.

## 2. Context

Support gets about 40 tickets a month from owners who forgot to pay rent or a supplier on time.
tally already has a worker (`worker.run_once`) that runs every 10 seconds; scheduled transfers should
be executed by a new job there. Transfers themselves are in `transfers.py` / `transfers.ts`.

## 3. Non-goals

- Recurring transfers (weekly, monthly). That is a separate ticket.
- A UI. Clients call the API.

## 4. Constraints

- Performance: the scheduling endpoint should be fast.
- Security: only the owner of the source account, or an admin, may schedule, see or cancel a
  scheduled transfer.
- Compatibility: `POST /transfers` does not change.
- Operational: no new dependencies. Execution must be idempotent: a worker crash after executing a
  scheduled transfer and before recording it must not move the money twice.

## 5. Interfaces

`POST /scheduled-transfers` `{from_account, to_account, amount, reference?, execute_on}`

- `execute_on` is a date (`2026-11-01`). The transfer executes on that day.
- 201 `{id, from_account, to_account, amount, reference, execute_on, status: "scheduled"}`
- 400 `invalid_date` if `execute_on` is today or in the past.

`GET /scheduled-transfers` lists the caller's scheduled transfers.

`DELETE /scheduled-transfers/{id}` cancels one: 204. A cancelled transfer stays in the list with
`status: "cancelled"`.

When the worker executes a scheduled transfer its status becomes `executed` and it gains
`transfer_id`. If the source account can't cover it, status becomes `failed` with
`failure_code: "insufficient_funds"`.

## 6. Acceptance criteria

1. Scheduling a transfer for tomorrow returns 201 and the transfer appears in `GET /scheduled-transfers`.
2. On the day, after the worker runs, the money has moved and the status is `executed`.
3. Scheduling for today executes the transfer immediately and returns 201.
4. Bob can't schedule a transfer from Alice's account (403).
5. The feature works reliably.
6. Cancelling before the day means the money never moves.

## 7. Verification plan

Unit tests for the date check; an integration test through `App.handle` with a fixed clock for
criteria 1 to 6. After deploy, watch the worker's error log for the first week.

## 8. Open questions

- What time of day does "on that day" mean? Ask product.
- Can a scheduled transfer be edited, or only cancelled? Default: only cancelled.
