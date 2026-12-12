# Part 2 Event Management API — Test-First RED Evidence

## Test-Only Phase

- **Date:** 2026-12-12
- **Python:** 3.12.2
- **Database:** Isolated local PostgreSQL test database
- **Production Event API code present during the run:** No
- **Command:**

```powershell
$env:TEST_DATABASE_URL='postgresql+psycopg://<redacted>@localhost:5432/event_ticket_booking_test'
$env:ENVIRONMENT='test'
.\.venv312\Scripts\python.exe -m pytest -ra --tb=line -p no:cacheprovider tests\integration\test_event_create_api.py tests\integration\test_event_read_api.py tests\integration\test_event_update_delete_api.py tests\integration\test_event_search_api.py
```

## Actual RED Result

- **Exit status:** 1
- **Collected:** 70
- **Failed:** 67
- **Passed:** 3
- **Errors:** 0
- **Skipped:** 0
- **Collection errors:** 0
- **Warning:** One upstream Starlette/AnyIO deprecation warning
- **Duration:** 47.82 seconds

Actual collection and progress:

```text
collected 70 items

tests\integration\test_event_create_api.py FFFFFFFFFFFFFFFFFFF           [ 27%]
tests\integration\test_event_read_api.py F.FFFFFFF                       [ 40%]
tests\integration\test_event_update_delete_api.py FFFFFFFFFFFFFFF.FFF.F  [ 70%]
tests\integration\test_event_search_api.py FFFFFFFFFFFFFFFFFFFFF         [100%]
================== 67 failed, 3 passed, 1 warning in 47.82s ===================
```

The 67 failures are execution-time failures because `/api/events` is not
registered yet; requests receive `404 Not Found` instead of the expected
success, validation, authentication, authorization, conflict, or filtered
results. The three passing cases assert `404` for nonexistent resources and
therefore also return 404 from the missing router; they are not counted as
evidence that those routes work. There are no import or collection errors.

Ruff passed for `app`, `alembic`, and `tests` before the RED run.

## Contract Assumptions Exercised by These Tests

No separate assessment document describing endpoint response shapes or search
parameter names was present in the repository during inspection. These tests
use the following explicit REST conventions, pending review:

- Create responds `201` with the Event object; detail and update respond `200`;
  delete responds `204`.
- List and search return `{items, total, page, page_size}` and use `page` /
  `page_size` pagination, with sizes limited to 100.
- Public list includes events whose `event_datetime` is at or after current
  UTC time.
- Search uses `name`, `venue`, `category`, `start_date`, `end_date`,
  `min_price`, and `max_price`; text matching is case-insensitive substring
  matching, and date bounds are inclusive calendar dates.
- Update uses partial `PATCH`; `event_code` is immutable.

Tests cover ADMIN/USER/anonymous access, input validation, duplicate codes,
detail retrieval, listing and pagination, upcoming filtering, individual and
combined search filters, update/delete, invalid UUIDs, nonexistent resources,
and database persistence.
