# Part 3 Ticket Booking API — Test-First RED Evidence

## Test-Only Phase

- **Date:** 2026-12-12
- **Python:** 3.12.2
- **Database:** Isolated local PostgreSQL test database
- **Booking API/service/repository implementation present during the run:** No
- **Endpoint under test:** `POST /api/events/{event_id}/book`
- **Test files:** `tests/integration/test_booking_api_validation.py`,
  `tests/integration/test_booking_authorization.py`,
  `tests/integration/test_booking_transactions.py`,
  `tests/integration/test_booking_concurrency.py`
- **Command:**

```powershell
$env:TEST_DATABASE_URL='postgresql+psycopg://<redacted>@localhost:5432/event_ticket_booking_test'
$env:ENVIRONMENT='test'
.\.venv312\Scripts\python.exe -m pytest -ra --tb=line -p no:cacheprovider tests\integration\test_booking_api_validation.py tests\integration\test_booking_authorization.py tests\integration\test_booking_transactions.py tests\integration\test_booking_concurrency.py
```

## Actual RED Result

- **Exit status:** 1
- **Collected:** 23
- **Failed:** 23
- **Passed:** 0
- **Errors:** 0
- **Skipped:** 0
- **Collection errors:** 0
- **Warning:** One upstream Starlette/AnyIO deprecation warning
- **Duration:** 6.19 seconds

Actual collection and summary:

```text
collected 23 items

tests\integration\test_booking_api_validation.py FFFFFFFFFFFFFF          [ 60%]
tests\integration\test_booking_authorization.py FFFF                     [ 78%]
tests\integration\test_booking_transactions.py FFFF                      [ 95%]
tests\integration\test_booking_concurrency.py F                          [100%]
======================== 23 failed, 1 warning in 6.19s ========================
```

All 23 failures are expected execution-time failures because the booking route
is not registered. Requests return `404 Not Found`; the tests expect endpoint
validation/authentication behavior, successful booking, or the specified
business/conflict response. The concurrent test gets `[404, 404]` instead of
one `201` and one `409`. No imports or collection failed.

The route tests use **409 Conflict** for a started event or insufficient
availability, **404** for a missing event, **422** for malformed path/body
input, and **401** for missing or invalid authentication. `201 Created` is
expected for a successful booking.

## Full Suite Baseline

Command:

```powershell
.\.venv312\Scripts\python.exe -m pytest -ra --tb=line -p no:cacheprovider
```

Result: **242 collected, 23 failed, 219 passed, 0 errors, 0 skipped**, with one
upstream Starlette/AnyIO deprecation warning. The failures are the new Booking
API tests; all 219 existing Part 1, Part 2, and Booking database-foundation
tests pass.

## Ruff

```text
ruff check app alembic tests
All checks passed!

ruff format --check tests\booking_api_support.py tests\integration\test_booking_api_validation.py tests\integration\test_booking_authorization.py tests\integration\test_booking_transactions.py tests\integration\test_booking_concurrency.py
5 files already formatted
```

## Coverage

The tests cover invalid event UUID, nonexistent and started events, zero,
negative, missing, and non-integer quantities, insufficient and exactly
remaining seat counts, USER/ADMIN authorization, anonymous and invalid-token
requests, Decimal total-price calculation and price snapshots, Booking fields
and associations, seat deduction, failed booking behavior, insert-failure
rollback, and two independent PostgreSQL sessions competing for the final seat.
