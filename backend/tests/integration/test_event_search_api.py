from datetime import UTC, datetime, timedelta

import pytest

from tests.event_api_support import create_event_client, persist_event


def search_events(db_session):
    now = datetime.now(UTC)
    entries = [
        {
            "event_code": "SEARCH-001",
            "name": "Jazz Night",
            "venue": "Grand Hall",
            "category": "CONCERT",
            "event_datetime": (now + timedelta(days=10)).isoformat(),
            "ticket_price": "50.00",
        },
        {
            "event_code": "SEARCH-002",
            "name": "Business Summit",
            "venue": "Harbor Center",
            "category": "CONFERENCE",
            "event_datetime": (now + timedelta(days=20)).isoformat(),
            "ticket_price": "100.00",
        },
        {
            "event_code": "SEARCH-003",
            "name": "City Championship",
            "venue": "Grand Arena",
            "category": "SPORTS",
            "event_datetime": (now + timedelta(days=30)).isoformat(),
            "ticket_price": "25.00",
        },
        {
            "event_code": "SEARCH-004",
            "name": "Classical Evening",
            "venue": "Grand Hall",
            "category": "THEATRE",
            "event_datetime": (now + timedelta(days=40)).isoformat(),
            "ticket_price": "75.00",
        },
    ]
    return [persist_event(db_session, **entry) for entry in entries]


@pytest.mark.parametrize(
    ("params", "expected_codes"),
    [
        ({"name": "jAzZ"}, ["SEARCH-001"]),
        ({"venue": "hArBoR"}, ["SEARCH-002"]),
        ({"category": "SPORTS"}, ["SEARCH-003"]),
        ({"start_date": "START_DAY_25"}, ["SEARCH-003", "SEARCH-004"]),
        ({"end_date": "END_DAY_15"}, ["SEARCH-001"]),
        ({"min_price": "100.00"}, ["SEARCH-002"]),
        ({"max_price": "25.00"}, ["SEARCH-003"]),
    ],
)
def test_search_supports_each_filter_individually(db_session, params, expected_codes):
    events = search_events(db_session)
    start = datetime.now(UTC).date() + timedelta(days=25)
    end = datetime.now(UTC).date() + timedelta(days=15)
    params = {
        key: (
            start.isoformat()
            if value == "START_DAY_25"
            else end.isoformat()
            if value == "END_DAY_15"
            else value
        )
        for key, value in params.items()
    }
    client = create_event_client(db_session)

    response = client.get("/api/events/search", params=params)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(expected_codes)
    assert {item["event_code"] for item in body["items"]} == set(expected_codes)
    assert {event.event_code for event in events} >= set(expected_codes)


def test_search_combines_all_filters(db_session):
    search_events(db_session)
    now = datetime.now(UTC).date()
    start_date = now + timedelta(days=19)
    end_date = now + timedelta(days=21)
    client = create_event_client(db_session)

    response = client.get(
        "/api/events/search",
        params={
            "name": "business",
            "venue": "harbor",
            "category": "CONFERENCE",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "min_price": "99.99",
            "max_price": "100.00",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["event_code"] == "SEARCH-002"


def test_search_paginates_results(db_session):
    search_events(db_session)
    client = create_event_client(db_session)

    response = client.get(
        "/api/events/search",
        params={"page": 2, "page_size": 2},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 4
    assert body["page"] == 2
    assert len(body["items"]) == 2


@pytest.mark.parametrize(
    "params",
    [
        {"category": "INVALID"},
        {"start_date": "not-a-date"},
        {"end_date": "not-a-date"},
        {"start_date": "2027-04-01", "end_date": "2027-03-01"},
        {"min_price": "-0.01"},
        {"max_price": "-0.01"},
        {"min_price": "1.239"},
        {"min_price": "100000000.00"},
        {"min_price": "50.00", "max_price": "25.00"},
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
    ],
)
def test_search_rejects_invalid_filters(db_session, params):
    client = create_event_client(db_session)

    response = client.get("/api/events/search", params=params)

    assert response.status_code == 422
