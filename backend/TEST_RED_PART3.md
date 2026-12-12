# Part 3 Booking Database Foundation — Test-First RED Evidence

## Test-Only Phase

- **Date:** 2026-12-12
- **Python:** 3.12.2
- **Database:** Isolated local PostgreSQL test database
- **Booking production model or migration present during the run:** No
- **Test files:** `tests/unit/test_booking_model.py`,
  `tests/integration/test_booking_database.py`,
  `tests/integration/test_booking_migrations.py`
- **Command:**

```powershell
$env:TEST_DATABASE_URL='postgresql+psycopg://<redacted>@localhost:5432/event_ticket_booking_test'
$env:ENVIRONMENT='test'
.\.venv312\Scripts\python.exe -m pytest -ra --tb=line -p no:cacheprovider tests\unit\test_booking_model.py tests\integration\test_booking_database.py tests\integration\test_booking_migrations.py
```

## Actual RED Result

- **Exit status:** 1
- **Collected:** 32
- **Failed:** 32
- **Passed:** 0
- **Errors:** 0
- **Skipped:** 0
- **Collection errors:** 0
- **Warning:** One upstream Starlette/AnyIO deprecation warning
- **Duration:** 3.29 seconds

Actual collection and progress:

```text
collected 32 items

tests\unit\test_booking_model.py FFFFFFFFFFF                             [ 34%]
tests\integration\test_booking_database.py FFFFFFFFFFFFFFF               [ 81%]
tests\integration\test_booking_migrations.py FFFFFF                      [100%]
======================== 32 failed, 1 warning in 3.29s ========================
```

All 11 unit cases and 15 PostgreSQL persistence cases fail at execution time
because `app.models.booking` has not been implemented. The 6 migration cases
fail because no Booking migration follows revision `20261212_0002`. These are
expected missing-functionality failures. All tests collected successfully;
there were no import or collection errors.

The full project run collected **219** tests and reported **32 failed, 187
passed, 0 errors, 0 skipped**, with one upstream Starlette/AnyIO deprecation
warning. All 187 existing Part 1 and Part 2 tests passed; the failures were the
new Booking tests only.

Ruff validation before the RED run:

```text
ruff check app alembic tests
All checks passed!

ruff format --check tests\unit\test_booking_model.py tests\integration\test_booking_database.py tests\integration\test_booking_migrations.py
3 files already formatted
```

## Coverage

The tests cover Booking UUID and timestamp defaults, UTC-aware timestamps,
nullable cancellation time, decimal money precision and zero-price acceptance,
positive ticket quantity, valid and invalid statuses, database check and
foreign-key constraints, User/Event relationships, multiple bookings for the
same user and event, immutable price snapshots, persistence and rollback, and
migration table shape, indexes, constraints, upgrade/downgrade, and preservation
of the existing User and Event tables.
