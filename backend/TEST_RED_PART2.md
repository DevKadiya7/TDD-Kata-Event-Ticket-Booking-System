# Part 2 Event Database Foundation — Test-First RED Evidence

## Test-Only Phase

- **Date:** 2026-12-12
- **Python:** 3.12.2
- **Database:** Isolated local PostgreSQL test database
- **Production Event code present during the run:** No
- **Command:**

```powershell
$env:TEST_DATABASE_URL='postgresql+psycopg://<redacted>@localhost:5432/event_ticket_booking_test'
$env:ENVIRONMENT='test'
.\.venv312\Scripts\python.exe -m pytest -ra --tb=line -p no:cacheprovider tests\unit\test_event_model.py tests\integration\test_event_database.py tests\integration\test_event_migrations.py
```

## Actual RED Result

- **Exit status:** 1
- **Collected:** 51
- **Failed:** 51
- **Errors:** 0
- **Skipped:** 0
- **Collection errors:** 0
- **Warning:** One upstream Starlette/AnyIO deprecation warning
- **Duration:** 5.83 seconds

Pytest collection and progress:

```text
collected 51 items

tests\unit\test_event_model.py FFFFFFFFFFFFFFFFFFFFFFFFFFF               [ 52%]
tests\integration\test_event_database.py FFFFFFFFFFFFFFFFFF              [ 88%]
tests\integration\test_event_migrations.py FFFFFF                        [100%]
======================== 51 failed, 1 warning in 5.83s ========================
```

The 27 unit-test cases fail during test execution because `app.schemas.event`
and `app.models.event` do not exist yet. The 18 PostgreSQL persistence cases
fail because the Event model is not implemented. The 6 migration cases fail
because the `events` table and Event Alembic revision do not exist. These are
expected missing-functionality failures, not import or collection errors.

The suite includes validation for required fields, text normalization and
blank rejection, category, decimal limits, seat ranges, timezone awareness,
UUID/default timestamp metadata and shared model metadata registration.
PostgreSQL coverage checks persistence, retrieval, uniqueness, constraints,
decimal and datetime round trips, multiple events, rollback recovery and
database constraints. Migration coverage checks table shape, data types,
uniqueness/indexes, checks, revision order, upgrade/downgrade, and preservation
of the authentication table.

Ruff check passed for `app`, `alembic`, and `tests` before the RED run.

## Repository-First RED Run

The repository is a separate implementation milestone, so repository behavior
was tested before adding its production module:

- **Command:** `python -m pytest -ra --tb=line -p no:cacheprovider tests\integration\test_event_repository.py`
- **Collected:** 3
- **Failed:** 3
- **Errors:** 0
- **Skipped:** 0

Actual result:

```text
tests\integration\test_event_repository.py FFF                           [100%]
======================== 3 failed, 1 warning in 2.10s ========================
```

All three tests failed during execution because
`app.repositories.event_repository` did not exist. There were no collection
errors; repository persistence, retrieval, duplicate rejection and rollback
remain unimplemented at this point.
