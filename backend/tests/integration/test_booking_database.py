import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError, StatementError

from tests.support import require_production_module


def booking_models():
    return require_production_module("app.models.booking")


def user_model():
    return require_production_module("app.models.user")


def event_model():
    return require_production_module("app.models.event")


def make_user():
    models = user_model()
    return models.User(
        name="Booking User",
        email=f"{uuid.uuid4()}@example.test",
        hashed_password="not-a-real-password-hash",
    )


def make_event(*, ticket_price: Decimal = Decimal("25.00")):
    models = event_model()
    return models.Event(
        event_code=f"BOOKING-{uuid.uuid4()}",
        name="Booking Test Event",
        venue="Main Hall",
        category=models.EventCategory.CONCERT,
        event_datetime=datetime(2027, 6, 1, 19, 30, tzinfo=UTC),
        ticket_price=ticket_price,
        total_seats=100,
        available_seats=100,
    )


def make_booking(user, event, **overrides):
    models = booking_models()
    values = {
        "user": user,
        "event": event,
        "tickets": 2,
        "total_price": Decimal("50.00"),
        "status": models.BookingStatus.CONFIRMED,
    }
    return models.Booking(**{**values, **overrides})


def make_booking_by_ids(*, user_id, event_id, **overrides):
    models = booking_models()
    values = {
        "user_id": user_id,
        "event_id": event_id,
        "tickets": 2,
        "total_price": Decimal("50.00"),
        "status": models.BookingStatus.CONFIRMED,
    }
    return models.Booking(**{**values, **overrides})


def persist_parents(db_session):
    user = make_user()
    event = make_event()
    db_session.add_all([user, event])
    db_session.commit()
    return user, event


def test_booking_persists_and_can_be_retrieved_by_uuid(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    booking = make_booking(user, event)
    db_session.add(booking)
    db_session.commit()

    persisted = db_session.get(models.Booking, booking.id)

    assert persisted is not None
    assert persisted.user_id == user.id
    assert persisted.event_id == event.id
    assert isinstance(persisted.id, uuid.UUID)


def test_booking_enforces_user_foreign_key(db_session):
    _, event = persist_parents(db_session)
    db_session.add(make_booking_by_ids(user_id=uuid.uuid4(), event_id=event.id))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_booking_enforces_event_foreign_key(db_session):
    user, _ = persist_parents(db_session)
    db_session.add(make_booking_by_ids(user_id=user.id, event_id=uuid.uuid4()))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


@pytest.mark.parametrize("tickets", [0, -1])
def test_database_rejects_non_positive_ticket_quantity(db_session, tickets):
    user, event = persist_parents(db_session)
    db_session.add(make_booking(user, event, tickets=tickets))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_database_rejects_negative_total_price(db_session):
    user, event = persist_parents(db_session)
    db_session.add(make_booking(user, event, total_price=Decimal("-0.01")))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_total_price_preserves_decimal_precision(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    price = Decimal("1234567.89")
    booking = make_booking(user, event, total_price=price)
    db_session.add(booking)
    db_session.commit()

    persisted = db_session.get(models.Booking, booking.id)

    assert persisted.total_price == price
    assert isinstance(persisted.total_price, Decimal)
    assert models.Booking.__table__.c.total_price.type.precision == 10
    assert models.Booking.__table__.c.total_price.type.scale == 2


def test_zero_total_price_is_valid(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    booking = make_booking(user, event, total_price=Decimal("0.00"))
    db_session.add(booking)
    db_session.commit()

    persisted = db_session.get(models.Booking, booking.id)

    assert persisted.total_price == Decimal("0.00")


def test_status_persists_as_confirmed_and_cancelled(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    confirmed = make_booking(user, event)
    cancelled_at = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
    cancelled = make_booking(
        user,
        event,
        status=models.BookingStatus.CANCELLED,
        cancelled_at=cancelled_at,
    )
    db_session.add_all([confirmed, cancelled])
    db_session.commit()
    db_session.expire_all()

    assert db_session.get(models.Booking, confirmed.id).status is models.BookingStatus.CONFIRMED
    persisted_cancelled = db_session.get(models.Booking, cancelled.id)
    assert persisted_cancelled.status is models.BookingStatus.CANCELLED
    assert persisted_cancelled.cancelled_at.tzinfo is not None
    assert persisted_cancelled.cancelled_at.astimezone(UTC) == cancelled_at


def test_booking_timestamp_persists_as_timezone_aware_utc(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    booking = make_booking(user, event)
    db_session.add(booking)
    db_session.commit()

    persisted = db_session.get(models.Booking, booking.id)

    assert persisted.booked_at.tzinfo is not None
    assert persisted.booked_at.utcoffset().total_seconds() == 0


def test_cancelled_at_is_nullable_for_new_booking(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    booking = make_booking(user, event)
    db_session.add(booking)
    db_session.commit()

    assert db_session.get(models.Booking, booking.id).cancelled_at is None


def test_event_price_change_does_not_change_booking_price_snapshot(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    booking = make_booking(user, event, total_price=Decimal("50.00"))
    db_session.add(booking)
    db_session.commit()

    event.ticket_price = Decimal("99.99")
    db_session.commit()
    db_session.expire_all()

    assert db_session.get(models.Booking, booking.id).total_price == Decimal("50.00")


def test_multiple_bookings_for_same_user_and_event_are_persisted(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    bookings = [make_booking(user, event), make_booking(user, event)]
    db_session.add_all(bookings)
    db_session.commit()

    persisted = db_session.query(models.Booking).filter_by(user_id=user.id, event_id=event.id).all()

    assert len(persisted) == 2


def test_failed_booking_insert_rolls_back_without_poisoning_transaction(db_session):
    models = booking_models()
    user, event = persist_parents(db_session)
    db_session.add(make_booking(user, event, tickets=0))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    assert db_session.query(models.Booking).count() == 0
    db_session.add(make_booking(user, event))
    db_session.commit()
    assert db_session.query(models.Booking).count() == 1


def test_database_rejects_unknown_booking_status(db_session):
    user, event = persist_parents(db_session)
    db_session.add(make_booking(user, event, status="PENDING"))

    with pytest.raises((IntegrityError, StatementError)):
        db_session.flush()
    db_session.rollback()
