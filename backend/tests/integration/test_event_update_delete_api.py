import pytest

from tests.event_api_support import (
    access_token,
    create_event_client,
    event_payload,
    persist_event,
)


def test_admin_can_partially_update_event(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-update-admin@example.com",
        role="ADMIN",
    )
    event = persist_event(db_session, event_code="UPDATE-001")

    response = client.patch(
        f"/api/events/{event.id}",
        json={"name": "Updated Event", "ticket_price": "89.50"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Event"
    assert response.json()["ticket_price"] == "89.50"
    assert response.json()["venue"] == "Main Hall"


def test_admin_can_update_all_permitted_event_fields(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-update-fields-admin@example.com",
        role="ADMIN",
    )
    event = persist_event(db_session, event_code="UPDATE-FIELDS-001")
    update = event_payload(
        event_code="IMMUTABLE-CODE",
        name="Updated Conference",
        venue="Conference Center",
        category="CONFERENCE",
        ticket_price="125.00",
        total_seats=300,
        available_seats=250,
    )
    update.pop("event_code")

    response = client.patch(
        f"/api/events/{event.id}",
        json=update,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["event_code"] == "UPDATE-FIELDS-001"
    assert body["name"] == "Updated Conference"
    assert body["venue"] == "Conference Center"
    assert body["category"] == "CONFERENCE"
    assert body["ticket_price"] == "125.00"
    assert body["total_seats"] == 300
    assert body["available_seats"] == 250


@pytest.mark.parametrize(
    "update",
    [
        {},
        {"name": " \t\n"},
        {"venue": ""},
        {"category": "FESTIVAL"},
        {"event_datetime": "2027-01-01T10:00:00"},
        {"ticket_price": "-1.00"},
        {"ticket_price": "1.239"},
        {"total_seats": 0},
        {"available_seats": -1},
        {"total_seats": 10, "available_seats": 11},
        {"event_code": "CHANGED-CODE"},
    ],
)
def test_invalid_or_immutable_event_update_is_rejected(db_session, update):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-invalid-update-admin@example.com",
        role="ADMIN",
    )
    event = persist_event(db_session, event_code="UPDATE-INVALID-001")

    response = client.patch(
        f"/api/events/{event.id}",
        json=update,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_user_cannot_update_event(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-update-user@example.com",
    )
    event = persist_event(db_session, event_code="UPDATE-USER-001")

    response = client.patch(
        f"/api/events/{event.id}",
        json={"name": "Unauthorized"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_update_event(db_session):
    client = create_event_client(db_session)
    event = persist_event(db_session, event_code="UPDATE-ANON-001")

    response = client.patch(f"/api/events/{event.id}", json={"name": "Unauthorized"})

    assert response.status_code == 401


def test_update_nonexistent_event_returns_404(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-update-missing-admin@example.com",
        role="ADMIN",
    )

    response = client.patch(
        "/api/events/00000000-0000-0000-0000-000000000001",
        json={"name": "Missing"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


def test_admin_can_delete_event(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-delete-admin@example.com",
        role="ADMIN",
    )
    event = persist_event(db_session, event_code="DELETE-001")

    response = client.delete(
        f"/api/events/{event.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 204
    assert client.get(f"/api/events/{event.id}").status_code == 404


def test_user_cannot_delete_event(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-delete-user@example.com",
    )
    event = persist_event(db_session, event_code="DELETE-USER-001")

    response = client.delete(
        f"/api/events/{event.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_delete_event(db_session):
    client = create_event_client(db_session)
    event = persist_event(db_session, event_code="DELETE-ANON-001")

    response = client.delete(f"/api/events/{event.id}")

    assert response.status_code == 401


def test_delete_nonexistent_event_returns_404(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-delete-missing-admin@example.com",
        role="ADMIN",
    )

    response = client.delete(
        "/api/events/00000000-0000-0000-0000-000000000001",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


def test_update_and_delete_reject_invalid_uuid(db_session):
    client = create_event_client(db_session)
    token = access_token(
        client,
        db_session,
        email="event-invalid-uuid-admin@example.com",
        role="ADMIN",
    )
    headers = {"Authorization": f"Bearer {token}"}

    update = client.patch("/api/events/not-a-uuid", json={"name": "Invalid"}, headers=headers)
    delete = client.delete("/api/events/not-a-uuid", headers=headers)

    assert update.status_code == 422
    assert delete.status_code == 422
