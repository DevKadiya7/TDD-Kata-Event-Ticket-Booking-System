# Event Ticket Booking System

## Project Description

A secure FastAPI and PostgreSQL Event Ticket Booking System developed for the Incubyte technical assessment.

Part 1 implements backend foundations and authentication. Part 2 adds the Event
database foundation: its SQLAlchemy model, Pydantic schemas, repository, and
PostgreSQL migration, plus Event Management APIs. Part 3 adds the Booking
database foundation with User/Event relationships and a PostgreSQL migration,
plus authenticated ticket booking with transactional seat allocation.
Cancellation behavior, booking history, payments, and refunds remain out of
scope.

## Technology Stack

- Python 3.12+
- FastAPI
- SQLAlchemy 2.0
- PostgreSQL 16+ (development and testing)
- Alembic
- Pydantic v2 / pydantic-settings
- bcrypt
- python-jose for JWT
- Pytest / HTTPX / pytest-cov
- Ruff

## Backend Architecture

The application separates API routes, Pydantic schemas, services, repositories,
SQLAlchemy models, database session management, and centralized security and
configuration modules. Part 1 is complete: PostgreSQL persistence, password
security, JWT authentication, registration/login, and database-backed role
authorization are implemented. The Event model and persistence foundation are
also implemented with Event Management APIs. The Booking model and database
relationships are implemented. Booking creation uses a service and repository
with a PostgreSQL conditional seat reservation and a single transaction for
seat deduction and booking persistence.

## Database Design

The initial Alembic migration creates a PostgreSQL `users` table:

| Column | Type | Constraints |
|---|---|---|
| `id` | UUID | Primary key |
| `name` | VARCHAR(255) | Required |
| `email` | VARCHAR(320) | Required, unique, indexed, case-insensitive unique index |
| `hashed_password` | VARCHAR(255) | Required |
| `role` | PostgreSQL enum | `USER` or `ADMIN`; defaults to `USER` |
| `created_at` | TIMESTAMPTZ | Required; database-generated timestamp |

Application registration normalizes email before persistence. The database also
has a unique index on `lower(email)` to protect against case-only duplicate
values. Public registration always assigns the `USER` role.

The Event migration creates an `events` table:

| Column | Type | Constraints |
|---|---|---|
| `id` | UUID | Primary key |
| `event_code` | VARCHAR(50) | Required, unique, indexed |
| `name` | VARCHAR(255) | Required, not blank |
| `venue` | VARCHAR(255) | Required, not blank |
| `category` | PostgreSQL enum | `CONCERT`, `CONFERENCE`, `SPORTS`, `THEATRE`, `OTHER` |
| `event_datetime` | TIMESTAMPTZ | Required |
| `ticket_price` | NUMERIC(10,2) | Required, non-negative |
| `total_seats` | INTEGER | Required, positive |
| `available_seats` | INTEGER | Required, between zero and total seats |
| `created_at` | TIMESTAMPTZ | Required, UTC-aware |
| `updated_at` | TIMESTAMPTZ | Required, UTC-aware |

Database check constraints protect price, seats, and non-blank text in addition
to Pydantic request validation. Event timestamps require an explicit timezone at
the schema boundary.

The Booking migration creates a `bookings` table:

| Column | Type | Constraints |
|---|---|---|
| `id` | UUID | Primary key |
| `user_id` | UUID | Required foreign key to `users.id`, indexed |
| `event_id` | UUID | Required foreign key to `events.id`, indexed |
| `tickets` | INTEGER | Required, positive |
| `total_price` | NUMERIC(10,2) | Required, non-negative snapshot of price at booking time |
| `status` | PostgreSQL enum | `CONFIRMED` or `CANCELLED`; defaults to `CONFIRMED` |
| `booked_at` | TIMESTAMPTZ | Required, UTC-aware |
| `cancelled_at` | TIMESTAMPTZ | Nullable |

Bookings belong to one user and one event; each can have multiple bookings.
Multiple separate bookings for the same user and event are allowed. A Booking
stores its own total-price snapshot, so a later Event price change does not
change existing bookings. Ticket booking atomically deducts seats as part of
creating a Booking. Booking cancellation is not implemented.

## API Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /health`
- `POST /api/events`
- `POST /api/events/{event_id}/book`
- `GET /api/events`
- `GET /api/events/search`
- `GET /api/events/{event_id}`
- `PATCH /api/events/{event_id}`
- `DELETE /api/events/{event_id}`

## Environment Configuration

Copy `backend/.env.example` to `backend/.env` and replace the placeholders with
local values. Never commit the real `.env` file. `DATABASE_URL` is used for
development, while `TEST_DATABASE_URL` is reserved for an isolated PostgreSQL
test database.

Install backend dependencies and create the local environment file:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate a JWT secret with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## PostgreSQL Test Database

Use the local environment file to start the isolated PostgreSQL test service:

```powershell
cd ..
docker compose --env-file backend\.env up -d postgres-test
```

The test database is expected to be local and its name must contain `test`.
The test fixtures use a PostgreSQL connection and roll back each test's outer
transaction. Never point `TEST_DATABASE_URL` at a development or production
database. The provided `.env.example` maps the test service to host port `5433`.

## Database Migrations

Set `DATABASE_URL` in `backend/.env` for development database work. The initial
migration creates `users`; the next migration creates `events` without changing
the authentication table:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic downgrade base
```

In `ENVIRONMENT=test`, Alembic uses `TEST_DATABASE_URL` instead of
`DATABASE_URL`.

## Running the Backend

After configuring `DATABASE_URL` and applying migrations, start the API from
the `backend` directory:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## Authentication API

The Part 1 API contract is:

- `POST /api/auth/register` — public registration; successful response `201`,
  duplicate email response `409`.
- `POST /api/auth/login` — public login; successful response `200`, invalid
  credentials response `401`.
- `GET /api/auth/me` — protected current-user identity endpoint; requires a
  bearer access token.
- `GET /health` — public health status.

Request and response schemas are available in the generated OpenAPI
documentation at `/docs`. Authentication failures use generic login responses;
protected routes look up the user and role from PostgreSQL on each request.

## Event Management API

The Event API uses the existing database-backed authentication dependency:

| Endpoint | Access | Success |
|---|---|---|
| `POST /api/events` | ADMIN | `201 Created`, Event response |
| `GET /api/events` | Public | `200 OK`, paginated upcoming Events |
| `GET /api/events/search` | Public | `200 OK`, paginated filtered Events |
| `GET /api/events/{event_id}` | Public | `200 OK`, Event response |
| `PATCH /api/events/{event_id}` | ADMIN | `200 OK`, updated Event response |
| `DELETE /api/events/{event_id}` | ADMIN | `204 No Content` |

ADMIN is read from the database for each protected operation. USER and
unauthenticated callers cannot create, update, or delete events. The request
body cannot set roles. Event codes are immutable after creation.

Create an event with an ADMIN bearer token:

```http
POST /api/events
Authorization: Bearer <access-token>
Content-Type: application/json

{
  "event_code": "SUMMER-CONCERT-001",
  "name": "Summer Concert",
  "venue": "Main Hall",
  "category": "CONCERT",
  "event_datetime": "2027-07-10T19:30:00+00:00",
  "ticket_price": "49.95",
  "total_seats": 500,
  "available_seats": 500
}
```

The response contains the event ID, event fields, and UTC-aware `created_at`
and `updated_at` timestamps. Monetary values are serialized as decimal strings.
The same Event object is returned by detail and update operations.

Public list and search responses use this envelope:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20
}
```

`GET /api/events?page=1&page_size=20` lists upcoming events ordered by event
datetime, then ID. An event is upcoming when its timezone-aware event datetime
is greater than or equal to the current UTC time. `page` starts at 1;
`page_size` defaults to 20 and must be between 1 and 100.

`GET /api/events/search` accepts any combination of:

| Query parameter | Behavior |
|---|---|
| `name` | Case-insensitive substring match |
| `venue` | Case-insensitive substring match |
| `category` | Exact category: `CONCERT`, `CONFERENCE`, `SPORTS`, `THEATRE`, `OTHER` |
| `start_date` | Inclusive UTC calendar date lower bound |
| `end_date` | Inclusive UTC calendar date upper bound |
| `min_price` | Inclusive minimum `NUMERIC(10,2)` price |
| `max_price` | Inclusive maximum `NUMERIC(10,2)` price |
| `page`, `page_size` | Same pagination rules as the public list |

Example: `/api/events/search?name=jazz&category=CONCERT&min_price=25.00&start_date=2027-07-01&page=1&page_size=10`.
Search filtering, count, ordering, and pagination execute in PostgreSQL.

`PATCH /api/events/{event_id}` accepts one or more mutable fields, for example:

```json
{"name": "Updated Concert", "ticket_price": "59.95"}
```

Omitted fields are preserved. Empty updates, null values, unknown fields,
invalid categories, naive datetimes, invalid prices, and inconsistent seat
counts return `422 Unprocessable Entity`. Other relevant errors are `401`
for missing/invalid authentication, `403` for a non-ADMIN caller, `404` for
unknown events, and `409` for duplicate event codes. Invalid UUIDs return `422`.

## Ticket Booking API

`POST /api/events/{event_id}/book` requires a bearer token. Any authenticated
USER or ADMIN may book tickets; the user ID is taken from the database-backed
authentication dependency, not from the request body.

Request:

```http
POST /api/events/4c218c36-9095-47ce-9024-686316f03f7e/book
Authorization: Bearer <access-token>
Content-Type: application/json

{"tickets": 2}
```

Successful response (`201 Created`):

```json
{
  "id": "ef71c57e-9478-4aeb-bb3a-f053821340cb",
  "user_id": "c1fd7adf-7a73-47dc-9854-413291683e66",
  "event_id": "4c218c36-9095-47ce-9024-686316f03f7e",
  "tickets": 2,
  "total_price": "99.90",
  "status": "CONFIRMED",
  "booked_at": "2027-01-15T12:00:00Z",
  "cancelled_at": null
}
```

Ticket quantity must be a positive JSON integer. The event must exist, not have
started, and have enough available seats. Invalid request data or UUIDs return
`422`; unauthenticated requests return `401`; an unknown event returns `404`;
an event that has started or has insufficient seats returns `409`. Unexpected
database errors return a generic `500` response without exposing internals.

The Event repository reserves seats with a PostgreSQL conditional
`UPDATE ... WHERE available_seats >= requested_tickets AND event_datetime > now
RETURNING ticket_price`. This single statement prevents overselling and
provides the price used for the booking-time Decimal snapshot. The reservation
and Booking insert are committed in the same transaction; an insert failure
rolls back the seat deduction as well.

## Password Policy

Passwords must contain at least 8 characters and at most 72 UTF-8 bytes to
remain compatible with bcrypt's input limit. Passwords are salted and hashed
with bcrypt; plaintext passwords are not stored.

## JWT Security

JWT access tokens are signed using the configured `JWT_SECRET_KEY` and
`JWT_ALGORITHM`. Only the HMAC algorithms HS256, HS384, and HS512 are allowed;
the configured algorithm must be on that allowlist. Tokens contain the user ID
in `sub`, with `iat` and `exp` claims. The default lifetime is 30 minutes.
Generate a unique secret for each environment and do not commit it.

## Testing

Run tests from `backend` after setting `TEST_DATABASE_URL` and
`ENVIRONMENT=test`:

```powershell
.\.venv\Scripts\python.exe -m pytest -ra
.\.venv\Scripts\ruff.exe check app alembic tests
```

The test suite uses an isolated PostgreSQL database; SQLite is not used as a
substitute. Database fixtures roll back changes between tests, and migration
tests verify upgrade and downgrade. Test-first development is required, with
test and implementation commits kept separate.

Latest combined Part 1, Part 2, and Booking database foundation verification:
**219 passed, 0 failed, 0 skipped**, including PostgreSQL-backed authentication,
Event API, Booking persistence, and migration upgrade/downgrade tests. Pytest
reports one upstream Starlette/AnyIO deprecation warning. Run all tests with
`python -m pytest -ra` from `backend`. `ruff check app alembic tests` passes;
Ruff format checking passes for the Booking model, migration, and test files.
The whole-project `ruff format --check app alembic tests` reports 8 existing
files outside this Booking change that would be reformatted; they were left
untouched. Historical test-first RED evidence is in
[`backend/TEST_RED.md`](backend/TEST_RED.md),
[`backend/TEST_RED_PART2.md`](backend/TEST_RED_PART2.md), and
[`backend/TEST_RED_PART2_API.md`](backend/TEST_RED_PART2_API.md), with Booking
test-first evidence in [`backend/TEST_RED_PART3.md`](backend/TEST_RED_PART3.md).

## My AI Usage

GitHub Copilot is being used to assist with architecture, test design, debugging, documentation, and implementation. All generated work is reviewed and verified through tests and Git inspection. ChatGPT usage is not represented unless a tool export is genuinely provided. No claimed AI history is fabricated.
