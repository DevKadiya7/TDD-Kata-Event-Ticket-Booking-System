from datetime import UTC, datetime, timedelta

import pytest

from tests.event_api_support import create_event_client, persist_event


def test_public_can_get_event_by_uuid(db_session):
    event = persist_event(db_session, event_code="READ-UUID-001")
    client = create_event_client(db_session)

    response = client.get(f"/api/events/{event.id}")

    assert response.status_code == 200
    assert response.json()["id"] == str(event.id)
    assert response.json()["event_code"] == "READ-UUID-001"


def test_get_event_returns_404_for_unknown_uuid(db_session):
    client = create_event_client(db_session)

    response = client.get("/api/events/00000000-0000-0000-0000-000000000001")

    assert response.status_code == 404


def test_get_event_rejects_invalid_uuid(db_session):
    client = create_event_client(db_session)

    response = client.get("/api/events/not-a-uuid")

    assert response.status_code == 422


def test_public_event_list_returns_upcoming_events_only(db_session):
    client = create_event_client(db_session)
    now = datetime.now(UTC)
    persist_event(
        db_session,
        event_code="PAST-001",
        event_datetime=(now - timedelta(days=1)).isoformat(),
    )
    upcoming = persist_event(
        db_session,
        event_code="FUTURE-001",
        event_datetime=(now + timedelta(days=1)).isoformat(),
    )

    response = client.get("/api/events")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert [item["id"] for item in body["items"]] == [str(upcoming.id)]


def test_event_list_supports_database_pagination(db_session):
    client = create_event_client(db_session)
    for index in range(5):
        persist_event(db_session, event_code=f"PAGE-{index:03}")

    first_page = client.get("/api/events", params={"page": 1, "page_size": 2})
    second_page = client.get("/api/events", params={"page": 2, "page_size": 2})

    assert first_page.status_code == second_page.status_code == 200
    first = first_page.json()
    second = second_page.json()
    assert first["total"] == second["total"] == 5
    assert first["page"] == 1
    assert first["page_size"] == 2
    assert len(first["items"]) == len(second["items"]) == 2
    assert {item["id"] for item in first["items"]}.isdisjoint(
        item["id"] for item in second["items"]
    )


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"page_size": 0},
        {"page_size": 101},
    ],
)
def test_event_list_rejects_invalid_pagination(db_session, params):
    client = create_event_client(db_session)

    response = client.get("/api/events", params=params)

    assert response.status_code == 422
