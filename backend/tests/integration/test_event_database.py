import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from tests.support import require_production_module


def event_model():
    return require_production_module("app.models.event")


def make_event(*, event_code: str = "CONCERT-001", **overrides):
    models = event_model()
    values = {
        "event_code": event_code,
        "name": "Live Music",
        "venue": "Main Hall",
        "category": models.EventCategory.CONCERT,
        "event_datetime": datetime(2027, 6, 1, 19, 30, tzinfo=UTC),
        "ticket_price": Decimal("49.95"),
        "total_seats": 500,
        "available_seats": 500,
    }
    return models.Event(**{**values, **overrides})


def test_event_is_persisted_successfully(db_session):
    models = event_model()
    event = make_event()

    db_session.add(event)
    db_session.commit()

    persisted = db_session.query(models.Event).filter_by(event_code="CONCERT-001").one()
    assert persisted.id is not None
    assert persisted.created_at is not None
    assert persisted.updated_at is not None


def test_event_can_be_retrieved_by_uuid(db_session):
    models = event_model()
    event = make_event()
    db_session.add(event)
    db_session.commit()

    persisted = db_session.get(models.Event, event.id)

    assert persisted is not None
    assert persisted.id == event.id
    assert isinstance(persisted.id, uuid.UUID)


def test_event_code_has_a_unique_database_index(db_session):
    event_model()
    indexes = inspect(db_session.connection()).get_indexes("events")

    assert any(
        index["unique"] and index["column_names"] == ["event_code"]
        for index in indexes
    )


def test_duplicate_event_code_is_rejected(db_session):
    db_session.add(make_event())
    db_session.commit()
    db_session.add(make_event(name="Duplicate"))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("name", "   "),
        ("name", "\t \n"),
        ("venue", ""),
        ("venue", "   "),
        ("venue", "\t \n"),
        ("ticket_price", Decimal("-0.01")),
        ("total_seats", 0),
        ("total_seats", -1),
        ("available_seats", -1),
        ("available_seats", 501),
    ],
)
def test_database_check_constraints_reject_invalid_values(db_session, field, value):
    db_session.add(make_event(**{field: value}))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_decimal_ticket_price_is_persisted_without_float_conversion(db_session):
    models = event_model()
    price = Decimal("1234567.89")
    event = make_event(ticket_price=price)
    db_session.add(event)
    db_session.commit()

    persisted = db_session.get(models.Event, event.id)

    assert persisted.ticket_price == price
    assert isinstance(persisted.ticket_price, Decimal)
    assert models.Event.__table__.c.ticket_price.type.precision == 10
    assert models.Event.__table__.c.ticket_price.type.scale == 2


def test_event_datetime_round_trips_as_timezone_aware(db_session):
    models = event_model()
    original = datetime.fromisoformat("2027-06-01T19:30:00+05:30")
    event = make_event(event_datetime=original)
    db_session.add(event)
    db_session.commit()

    persisted = db_session.get(models.Event, event.id)

    assert persisted.event_datetime.tzinfo is not None
    assert persisted.event_datetime.utcoffset() is not None
    assert persisted.event_datetime.astimezone(UTC) == original.astimezone(UTC)


def test_multiple_events_with_different_codes_can_be_persisted(db_session):
    models = event_model()
    db_session.add_all(
        [
            make_event(event_code="CONCERT-001"),
            make_event(event_code="CONCERT-002", name="Second Event"),
        ]
    )
    db_session.commit()

    assert db_session.query(models.Event).count() == 2


def test_failed_insert_can_be_rolled_back_without_poisoning_session(db_session):
    models = event_model()
    db_session.add(make_event(event_code="CONCERT-001"))
    db_session.commit()
    db_session.add(make_event(event_code="CONCERT-001", name="Duplicate"))

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    assert db_session.query(models.Event).count() == 1
    db_session.add(make_event(event_code="CONCERT-002", name="After rollback"))
    db_session.commit()
    assert db_session.query(models.Event).count() == 2


def test_persisted_event_timestamps_are_utc_aware(db_session):
    models = event_model()
    event = make_event()
    db_session.add(event)
    db_session.commit()

    persisted = db_session.get(models.Event, event.id)

    assert persisted.created_at.utcoffset().total_seconds() == 0
    assert persisted.updated_at.utcoffset().total_seconds() == 0
