import pytest

from tests.event_api_support import access_token, create_event_client, event_payload
from tests.support import require_production_module


def test_admin_can_create_event(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-create-admin@example.com",
        role="ADMIN",
    )

    response = client.post(
        "/api/events",
        json=event_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["event_code"] == "API-CONCERT-001"
    assert body["name"] == "Live Music"
    assert body["venue"] == "Main Hall"
    assert body["category"] == "CONCERT"
    assert body["ticket_price"] == "49.95"
    assert body["available_seats"] == 500
    assert "id" in body
    assert "created_at" in body
    assert "updated_at" in body


def test_admin_event_creation_persists_to_database(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-persist-admin@example.com",
        role="ADMIN",
    )

    response = client.post(
        "/api/events",
        json=event_payload(event_code="PERSIST-001"),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    event_model = require_production_module("app.models.event").Event
    assert db_session.query(event_model).filter_by(event_code="PERSIST-001").count() == 1


def test_user_cannot_create_event(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-create-user@example.com",
    )

    response = client.post(
        "/api/events",
        json=event_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_create_event(db_session):
    client = create_event_client(db_session)

    response = client.post("/api/events", json=event_payload())

    assert response.status_code == 401


def test_duplicate_event_code_returns_conflict(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-duplicate-admin@example.com",
        role="ADMIN",
    )
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/events", json=event_payload(), headers=headers).status_code == 201

    response = client.post(
        "/api/events",
        json=event_payload(name="Duplicate Name"),
        headers=headers,
    )

    assert response.status_code == 409
    assert "IntegrityError" not in response.text


@pytest.mark.parametrize(
    "overrides",
    [
        {"event_code": ""},
        {"name": ""},
        {"name": " \t\n"},
        {"venue": ""},
        {"venue": " \t\n"},
        {"category": "FESTIVAL"},
        {"event_datetime": "2027-01-01T10:00:00"},
        {"ticket_price": "-0.01"},
        {"ticket_price": "1.239"},
        {"ticket_price": "100000000.00"},
        {"total_seats": 0},
        {"total_seats": -1},
        {"available_seats": -1},
        {"total_seats": 2, "available_seats": 3},
    ],
)
def test_invalid_event_creation_payload_returns_validation_error(db_session, overrides):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-invalid-admin@example.com",
        role="ADMIN",
    )

    response = client.post(
        "/api/events",
        json=event_payload(**overrides),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
