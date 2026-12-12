# Event Ticket Booking System

## Project Description

A secure FastAPI and PostgreSQL Event Ticket Booking System developed for the Incubyte technical assessment.

Part 1 implements backend foundations and authentication. Part 2 adds the Event
database foundation: its SQLAlchemy model, Pydantic schemas, repository, and
PostgreSQL migration. Event management APIs and ticket booking remain out of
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
also implemented; event APIs and booking remain out of scope.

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
the schema boundary. No Event API or booking behavior is included.

## API Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /health`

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

Latest combined Part 1 and Part 2 verification: **117 passed, 0 failed, 0
skipped** against PostgreSQL. Event-only tests: **58 passed**. All eight
authentication and Event migration tests pass; Ruff passes for `app`, `alembic`,
and `tests`. Pytest reports one upstream Starlette/AnyIO deprecation warning.
Test-first RED evidence is in [`backend/TEST_RED.md`](backend/TEST_RED.md) and
[`backend/TEST_RED_PART2.md`](backend/TEST_RED_PART2.md).

## My AI Usage

GitHub Copilot is being used to assist with architecture, test design, debugging, documentation, and implementation. All generated work is reviewed and verified through tests and Git inspection. ChatGPT usage is not represented unless a tool export is genuinely provided. No claimed AI history is fabricated.
