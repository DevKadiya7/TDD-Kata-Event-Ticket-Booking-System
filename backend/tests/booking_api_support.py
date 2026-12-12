import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.support import create_test_client, require_production_module

_MISSING = object()


def create_booking_user(
    db_session: Session,
    *,
    role: str = "USER",
):
    models = require_production_module("app.models.user")
    security = require_production_module("app.core.security")
    user = models.User(
        name="Booking API User",
        email=f"{uuid.uuid4()}@example.test",
        hashed_password="not-a-real-password-hash",
        role=models.Role(role),
    )
    db_session.add(user)
    db_session.commit()
    return user, security.create_access_token(str(user.id))


def create_booking_event(
    db_session: Session,
    *,
    tickets: int = 5,
    available_seats: int | None = None,
    ticket_price: Decimal = Decimal("12.35"),
    event_datetime: datetime | None = None,
):
    models = require_production_module("app.models.event")
    event = models.Event(
        event_code=f"BOOK-API-{uuid.uuid4()}",
        name="Booking API Event",
        venue="Booking Test Hall",
        category=models.EventCategory.CONCERT,
        event_datetime=event_datetime or datetime.now(UTC) + timedelta(days=30),
        ticket_price=ticket_price,
        total_seats=tickets,
        available_seats=(tickets if available_seats is None else available_seats),
    )
    db_session.add(event)
    db_session.commit()
    return event


def booking_client(db_session: Session) -> TestClient:
    return create_test_client(db_session)


def book_tickets(
    client: TestClient,
    event_id: uuid.UUID | str,
    tickets: object = _MISSING,
    *,
    token: str | None,
):
    headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
    return client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": tickets} if tickets is not _MISSING else {},
        headers=headers,
    )
