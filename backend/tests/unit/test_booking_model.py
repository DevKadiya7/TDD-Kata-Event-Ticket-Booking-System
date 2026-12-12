import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import CheckConstraint, Numeric

from tests.support import require_production_module


def booking_models():
    return require_production_module("app.models.booking")


def test_booking_has_uuid_primary_key_default():
    models = booking_models()
    id_column = models.Booking.__table__.c.id

    assert callable(id_column.default.arg)
    assert isinstance(id_column.default.arg(None), uuid.UUID)


def test_booking_has_required_fields_and_decimal_money_type():
    models = booking_models()
    table = models.Booking.__table__

    assert {
        "id",
        "user_id",
        "event_id",
        "tickets",
        "total_price",
        "status",
        "booked_at",
        "cancelled_at",
    } == set(table.c.keys())
    assert isinstance(table.c.total_price.type, Numeric)
    assert table.c.total_price.type.precision == 10
    assert table.c.total_price.type.scale == 2
    assert table.c.cancelled_at.nullable is True
    assert all(table.c[name].type.timezone is True for name in ("booked_at", "cancelled_at"))


def test_booking_ticket_and_price_check_constraints_are_registered():
    models = booking_models()
    checks = {
        constraint.name: str(constraint.sqltext)
        for constraint in models.Booking.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    }

    assert "ck_bookings_tickets_positive" in checks
    assert "ck_bookings_total_price_non_negative" in checks
    assert "tickets > 0" in checks["ck_bookings_tickets_positive"]
    assert "total_price >= 0" in checks["ck_bookings_total_price_non_negative"]


def test_booking_model_is_registered_in_shared_metadata():
    base = require_production_module("app.db.base").Base
    booking_models()

    assert "bookings" in base.metadata.tables


def test_booking_model_uses_uuid_default_and_utc_booked_at_default():
    models = booking_models()
    table = models.Booking.__table__
    booked_at_default = table.c.booked_at.default.arg

    assert table.c.booked_at.type.timezone is True
    assert isinstance(booked_at_default(None), datetime)
    assert booked_at_default(None).utcoffset().total_seconds() == 0


def test_booking_enum_contains_confirmed_and_cancelled_statuses():
    models = booking_models()

    assert models.BookingStatus.CONFIRMED.value == "CONFIRMED"
    assert models.BookingStatus.CANCELLED.value == "CANCELLED"
    assert models.Booking.__table__.c.status.nullable is False


def test_booking_enum_rejects_unknown_status():
    models = booking_models()

    with pytest.raises(ValueError):
        models.BookingStatus("PENDING")


def make_user():
    user_models = require_production_module("app.models.user")
    return user_models.User(
        name="Booking User",
        email=f"{uuid.uuid4()}@example.test",
        hashed_password="not-a-real-password-hash",
    )


def make_event():
    event_models = require_production_module("app.models.event")
    return event_models.Event(
        event_code=f"BOOKING-{uuid.uuid4()}",
        name="Booking Test Event",
        venue="Main Hall",
        category=event_models.EventCategory.CONCERT,
        event_datetime=datetime(2027, 6, 1, 19, 30, tzinfo=UTC),
        ticket_price=Decimal("25.00"),
        total_seats=100,
        available_seats=100,
    )


def make_booking(*, user=None, event=None):
    models = booking_models()
    return models.Booking(
        user=user or make_user(),
        event=event or make_event(),
        tickets=2,
        total_price=Decimal("50.00"),
        status=models.BookingStatus.CONFIRMED,
    )


def test_valid_booking_construction_has_positive_quantity():
    booking = make_booking()

    assert booking.tickets == 2
    assert booking.total_price == Decimal("50.00")


def test_booking_belongs_to_one_user_and_event():
    user = make_user()
    event = make_event()
    booking = make_booking(user=user, event=event)

    assert booking.user is user
    assert booking.event is event


def test_user_and_event_relationships_expose_multiple_bookings():
    user = make_user()
    event = make_event()
    first = make_booking(user=user, event=event)
    second = make_booking(user=user, event=event)

    assert first in user.bookings
    assert second in user.bookings
    assert first in event.bookings
    assert second in event.bookings


def test_same_user_can_create_separate_bookings_for_same_event():
    booking_models()
    user = make_user()
    event = make_event()
    first = make_booking(user=user, event=event)
    second = make_booking(user=user, event=event)

    assert first.id != second.id
    assert first.user is second.user
    assert first.event is second.event
    assert len(user.bookings) == 2
