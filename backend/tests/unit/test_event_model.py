import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from tests.support import require_production_module


def event_schemas():
    return require_production_module("app.schemas.event")


def event_models():
    return require_production_module("app.models.event")


def valid_event_payload() -> dict[str, object]:
    return {
        "event_code": "CONCERT-001",
        "name": "  Live Music  ",
        "venue": "  Main Hall  ",
        "category": "CONCERT",
        "event_datetime": datetime(2027, 6, 1, 19, 30, tzinfo=UTC),
        "ticket_price": Decimal("49.95"),
        "total_seats": 500,
        "available_seats": 500,
    }


def test_valid_event_construction_normalizes_required_text():
    schemas = event_schemas()

    event = schemas.EventCreate(**valid_event_payload())

    assert event.event_code == "CONCERT-001"
    assert event.name == "Live Music"
    assert event.venue == "Main Hall"
    assert event.category.value == "CONCERT"
    assert event.ticket_price == Decimal("49.95")


@pytest.mark.parametrize(
    "field",
    [
        "event_code",
        "name",
        "venue",
        "category",
        "event_datetime",
        "ticket_price",
        "total_seats",
        "available_seats",
    ],
)
def test_required_event_fields_cannot_be_missing(field: str):
    schemas = event_schemas()
    payload = valid_event_payload()
    del payload[field]

    with pytest.raises(ValidationError):
        schemas.EventCreate(**payload)


@pytest.mark.parametrize("field", ["name", "venue"])
@pytest.mark.parametrize("value", ["", "   ", "\t \n"])
def test_event_name_and_venue_cannot_be_blank(field: str, value: str):
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(**{**valid_event_payload(), field: value})


def test_invalid_event_category_is_rejected():
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(**{**valid_event_payload(), "category": "FESTIVAL"})


def test_negative_ticket_price_is_rejected():
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(**{**valid_event_payload(), "ticket_price": Decimal("-0.01")})


@pytest.mark.parametrize(
    "price",
    [Decimal("12.345"), Decimal("100000000.00")],
)
def test_invalid_decimal_precision_is_rejected(price: Decimal):
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(**{**valid_event_payload(), "ticket_price": price})


@pytest.mark.parametrize("total_seats", [0, -1])
def test_total_seats_must_be_positive(total_seats: int):
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(**{**valid_event_payload(), "total_seats": total_seats})


def test_available_seats_cannot_be_negative():
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(**{**valid_event_payload(), "available_seats": -1})


def test_available_seats_cannot_exceed_total_seats():
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(
            **{**valid_event_payload(), "total_seats": 10, "available_seats": 11}
        )


def test_zero_available_seats_is_valid():
    schemas = event_schemas()

    event = schemas.EventCreate(
        **{**valid_event_payload(), "total_seats": 10, "available_seats": 0}
    )

    assert event.available_seats == 0


def test_timezone_aware_event_datetime_is_valid():
    schemas = event_schemas()
    event_datetime = datetime.fromisoformat("2027-06-01T19:30:00+05:30")

    event = schemas.EventCreate(
        **{**valid_event_payload(), "event_datetime": event_datetime}
    )

    assert event.event_datetime.utcoffset().total_seconds() == 19800


def test_timezone_naive_event_datetime_is_rejected():
    schemas = event_schemas()

    with pytest.raises(ValidationError):
        schemas.EventCreate(
            **{
                **valid_event_payload(),
                "event_datetime": datetime(2027, 6, 1, 19, 30),
            }
        )


def test_event_uuid_default_generates_uuid():
    models = event_models()
    id_column = models.Event.__table__.c.id

    assert callable(id_column.default.arg)
    assert isinstance(id_column.default.arg(None), uuid.UUID)


def test_event_timestamps_use_utc_aware_defaults():
    models = event_models()
    table = models.Event.__table__
    created_default = table.c.created_at.default.arg
    updated_default = table.c.updated_at.default.arg

    assert table.c.created_at.type.timezone is True
    assert table.c.updated_at.type.timezone is True
    assert created_default(None).utcoffset().total_seconds() == 0
    assert updated_default(None).utcoffset().total_seconds() == 0


def test_event_model_is_registered_in_shared_metadata():
    base = require_production_module("app.db.base").Base
    event_models()

    assert "events" in base.metadata.tables
