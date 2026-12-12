import pytest

from tests.booking_api_support import (
    book_tickets,
    booking_client,
    create_booking_event,
    create_booking_user,
)


@pytest.mark.parametrize("role", ["USER", "ADMIN"])
def test_authenticated_user_or_admin_can_book(db_session, role):
    _, token = create_booking_user(db_session, role=role)
    event = create_booking_event(db_session)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 1, token=token)

    assert response.status_code == 201
    assert response.json()["status"] == "CONFIRMED"


def test_unauthenticated_user_cannot_book(db_session):
    event = create_booking_event(db_session)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 1, token=None)

    assert response.status_code == 401


def test_invalid_bearer_token_cannot_book(db_session):
    event = create_booking_event(db_session)
    client = booking_client(db_session)

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 1},
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401
