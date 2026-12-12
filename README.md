# Event Ticket Booking System

## Project Description

A secure FastAPI and PostgreSQL Event Ticket Booking System developed for the Incubyte technical assessment.

Part 1 implements backend foundations and authentication. Event management and ticket booking are intentionally out of scope.

## Technology Stack

- Python 3.12+
- FastAPI
- SQLAlchemy 2.0
- PostgreSQL 16
- Alembic
- Pydantic v2 / pydantic-settings
- bcrypt
- python-jose for JWT
- Pytest / HTTPX / pytest-cov
- Ruff

## Backend Architecture

The application uses API routes, Pydantic schemas, service and repository layers, SQLAlchemy models, and centralized security/configuration modules.

## Database Design

The `users` table contains UUID primary key, name, normalized unique email, bcrypt password hash, controlled USER/ADMIN role, and UTC creation timestamp.

## API Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /health`

## Environment Configuration

Copy `backend/.env.example` to `backend/.env` and provide local values. Never commit the real `.env` file.

Generate a JWT secret with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## PostgreSQL Test Database

Use Docker Compose with variables supplied through a local untracked environment file:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd ..
```

Detailed migration and test commands will be added as implementation progresses.

## Testing

Test-first development is required. Test and implementation commits are kept separate.

## # My AI Usage

GitHub Copilot is being used to assist with architecture, test design, debugging, documentation, and implementation. All generated work is reviewed and verified through tests and Git inspection. ChatGPT usage is not represented unless a tool export is genuinely provided. No claimed AI history is fabricated.
