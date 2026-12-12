import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from tests.booking_api_support import (
    book_tickets,
    booking_client,
    create_booking_event,
    create_booking_user,
)
from tests.support import require_production_module


def test_booking_invalid_event_uuid_returns_validation_error(db_session):
    _, token = create_booking_user(db_session)
    client = booking_client(db_session)

    response = book_tickets(client, "not-a-uuid", 1, token=token)

    assert response.status_code == 422


def test_booking_nonexistent_event_returns_not_found(db_session):
    _, token = create_booking_user(db_session)
    client = booking_client(db_session)

    response = book_tickets(client, uuid.uuid4(), 1, token=token)

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


@pytest.mark.parametrize("tickets", [0, -1, -3])
def test_booking_rejects_non_positive_ticket_quantity(db_session, tickets):
    _, token = create_booking_user(db_session)
    event = create_booking_event(db_session)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, tickets, token=token)

    assert response.status_code == 422


def test_booking_rejects_missing_ticket_quantity(db_session):
    _, token = create_booking_user(db_session)
    event = create_booking_event(db_session)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, token=token)

    assert response.status_code == 422


@pytest.mark.parametrize("tickets", [1.5, "not-an-integer", True])
def test_booking_rejects_non_integer_ticket_quantity(db_session, tickets):
    _, token = create_booking_user(db_session)
    event = create_booking_event(db_session)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, tickets, token=token)

    assert response.status_code == 422


def test_booking_rejects_event_that_has_already_started(db_session):
    _, token = create_booking_user(db_session)
    event = create_booking_event(
        db_session,
        event_datetime=datetime.now(UTC) - timedelta(minutes=1),
    )
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 1, token=token)

    assert response.status_code == 409


def test_booking_rejects_quantity_above_available_seats(db_session):
    _, token = create_booking_user(db_session)
    event = create_booking_event(db_session, tickets=3, available_seats=2)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 3, token=token)

    assert response.status_code == 409
    event_model = require_production_module("app.models.event").Event
    booking_model = require_production_module("app.models.booking").Booking
    assert db_session.get(event_model, event.id).available_seats == 2
    assert db_session.query(booking_model).filter_by(event_id=event.id).count() == 0


def test_booking_exactly_all_remaining_seats_succeeds(db_session):
    _, token = create_booking_user(db_session)
    event = create_booking_event(db_session, tickets=3, available_seats=2)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 2, token=token)

    assert response.status_code == 201
    event_model = require_production_module("app.models.event").Event
    assert db_session.get(event_model, event.id).available_seats == 0


def test_successful_booking_returns_booking_details_and_price_snapshot(db_session):
    user, token = create_booking_user(db_session)
    event = create_booking_event(
        db_session,
        tickets=6,
        available_seats=6,
        ticket_price=Decimal("12.35"),
    )
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 2, token=token)

    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["user_id"] == str(user.id)
    assert body["event_id"] == str(event.id)
    assert body["tickets"] == 2
    assert body["total_price"] == "24.70"
    assert body["status"] == "CONFIRMED"
    assert body["cancelled_at"] is None
    booked_at = datetime.fromisoformat(body["booked_at"])
    assert booked_at.tzinfo is not None
    assert booked_at.utcoffset() is not None

    event_model = require_production_module("app.models.event").Event
    booking_models = require_production_module("app.models.booking")
    assert db_session.get(event_model, event.id).available_seats == 4
    booking = db_session.get(booking_models.Booking, uuid.UUID(body["id"]))
    assert booking.user_id == user.id
    assert booking.event_id == event.id
    assert booking.total_price == Decimal("24.70")


def test_booking_snapshot_is_not_changed_by_later_event_price_update(db_session):
    _, token = create_booking_user(db_session)
    event = create_booking_event(
        db_session,
        tickets=4,
        ticket_price=Decimal("10.25"),
    )
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 2, token=token)

    assert response.status_code == 201
    booking_model = require_production_module("app.models.booking").Booking
    event.ticket_price = Decimal("99.99")
    db_session.commit()
    db_session.expire_all()

    booking = db_session.query(booking_model).filter_by(event_id=event.id).one()
    assert booking.total_price == Decimal("20.50")
