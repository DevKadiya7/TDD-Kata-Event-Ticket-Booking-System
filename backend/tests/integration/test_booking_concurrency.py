import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.support import require_production_module


def test_concurrent_bookings_cannot_oversell_final_seat(database_engine):
    user_models = require_production_module("app.models.user")
    event_models = require_production_module("app.models.event")
    booking_models = require_production_module("app.models.booking")
    security = require_production_module("app.core.security")
    users = [
        user_models.User(
            name=f"Concurrent Booker {index}",
            email=f"{uuid.uuid4()}@example.test",
            hashed_password="not-a-real-password-hash",
        )
        for index in range(2)
    ]
    event = event_models.Event(
        event_code=f"BOOK-RACE-{uuid.uuid4()}",
        name="Concurrent Booking Event",
        venue="Concurrency Hall",
        category=event_models.EventCategory.CONCERT,
        event_datetime=datetime.now(UTC) + timedelta(days=30),
        ticket_price=Decimal("5.00"),
        total_seats=2,
        available_seats=1,
    )

    with Session(database_engine) as setup_session:
        setup_session.add_all([*users, event])
        setup_session.commit()
        user_ids = [user.id for user in users]
        event_id = event.id

    tokens = [security.create_access_token(str(user_id)) for user_id in user_ids]
    app = require_production_module("app.main").app
    session_module = require_production_module("app.db.session")

    def independent_db_session():
        with session_module.SessionLocal() as session:
            yield session

    previous_override = app.dependency_overrides.get(session_module.get_db)
    app.dependency_overrides[session_module.get_db] = independent_db_session
    barrier = Barrier(2)

    def place_booking(token: str):
        with TestClient(app, raise_server_exceptions=False) as client:
            barrier.wait(timeout=10)
            return client.post(
                f"/api/events/{event_id}/book",
                json={"tickets": 1},
                headers={"Authorization": f"Bearer {token}"},
            )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(place_booking, tokens))

        assert sorted(response.status_code for response in responses) == [201, 409]
        with Session(database_engine) as verify_session:
            persisted_event = verify_session.get(event_models.Event, event_id)
            bookings = (
                verify_session.query(booking_models.Booking).filter_by(event_id=event_id).all()
            )
            assert persisted_event.available_seats == 0
            assert sum(booking.tickets for booking in bookings) == 1
            assert len(bookings) == 1
            assert sum(booking.tickets for booking in bookings) <= persisted_event.total_seats
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(session_module.get_db, None)
        else:
            app.dependency_overrides[session_module.get_db] = previous_override
        with Session(database_engine) as cleanup_session:
            cleanup_session.query(booking_models.Booking).filter_by(event_id=event_id).delete()
            cleanup_session.query(event_models.Event).filter_by(id=event_id).delete()
            cleanup_session.query(user_models.User).filter(
                user_models.User.id.in_(user_ids)
            ).delete(synchronize_session=False)
            cleanup_session.commit()
