from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.support import create_test_client, require_production_module


def create_event_client(db_session: Session) -> TestClient:
    return create_test_client(db_session)


def access_token(
    client: TestClient,
    db_session: Session,
    *,
    email: str,
    role: str = "USER",
) -> str:
    registered = client.post(
        "/api/auth/register",
        json={
            "name": "Event API User",
            "email": email,
            "password": "SecurePassword123",
        },
    )
    assert registered.status_code == 201

    if role == "ADMIN":
        users = require_production_module("app.models.user")
        user = db_session.query(users.User).filter_by(email=email).one()
        user.role = users.Role.ADMIN
        db_session.commit()

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "SecurePassword123"},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


def event_payload(**overrides) -> dict[str, object]:
    values: dict[str, object] = {
        "event_code": "API-CONCERT-001",
        "name": "Live Music",
        "venue": "Main Hall",
        "category": "CONCERT",
        "event_datetime": (datetime.now(UTC) + timedelta(days=30)).isoformat(),
        "ticket_price": "49.95",
        "total_seats": 500,
        "available_seats": 500,
    }
    return {**values, **overrides}


def persist_event(db_session: Session, **overrides):
    models = require_production_module("app.models.event")
    values = event_payload(**overrides)
    event = models.Event(
        **{
            **values,
            "category": models.EventCategory(values["category"]),
            "event_datetime": datetime.fromisoformat(values["event_datetime"]),
            "ticket_price": Decimal(str(values["ticket_price"])),
        }
    )
    db_session.add(event)
    db_session.commit()
    return event
