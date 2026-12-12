from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from tests.support import require_production_module


def event_model():
    return require_production_module("app.models.event")


def event_repository(db_session):
    repository_module = require_production_module("app.repositories.event_repository")
    return repository_module.EventRepository(db_session)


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


def test_repository_creates_and_persists_event(db_session):
    event = event_repository(db_session).create(make_event())

    assert event.id is not None
    assert event.event_code == "CONCERT-001"
    assert db_session.get(type(event), event.id) is not None


def test_repository_retrieves_event_by_uuid_and_code(db_session):
    repository = event_repository(db_session)
    created = repository.create(make_event())

    assert repository.get_by_id(created.id).id == created.id
    assert repository.get_by_event_code("CONCERT-001").id == created.id
    assert repository.get_by_event_code("MISSING") is None


def test_repository_rejects_duplicate_event_code_and_rolls_back(db_session):
    repository = event_repository(db_session)
    repository.create(make_event())

    with pytest.raises(IntegrityError):
        repository.create(make_event(name="Duplicate"))

    assert repository.get_by_event_code("CONCERT-001") is not None
    assert repository.create(make_event(event_code="CONCERT-002")).event_code == "CONCERT-002"
