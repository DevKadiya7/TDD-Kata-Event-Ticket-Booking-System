import uuid
from decimal import Decimal

from sqlalchemy import text

from tests.booking_api_support import (
    book_tickets,
    booking_client,
    create_booking_event,
    create_booking_user,
)
from tests.support import require_production_module


def test_successful_booking_commits_booking_and_seat_deduction_together(db_session):
    user, token = create_booking_user(db_session)
    event = create_booking_event(db_session, tickets=5, available_seats=5)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 3, token=token)

    assert response.status_code == 201
    event_model = require_production_module("app.models.event").Event
    booking_model = require_production_module("app.models.booking").Booking
    booking = db_session.query(booking_model).filter_by(event_id=event.id).one()
    assert booking.user_id == user.id
    assert booking.tickets == 3
    assert db_session.get(event_model, event.id).available_seats == 2


def test_failed_booking_creates_no_record_and_does_not_deduct_seats(db_session):
    _, token = create_booking_user(db_session)
    event = create_booking_event(db_session, tickets=4, available_seats=1)
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 2, token=token)

    assert response.status_code == 409
    event_model = require_production_module("app.models.event").Event
    booking_model = require_production_module("app.models.booking").Booking
    assert db_session.get(event_model, event.id).available_seats == 1
    assert db_session.query(booking_model).filter_by(event_id=event.id).count() == 0


def test_booking_insert_failure_rolls_back_seat_deduction(db_session):
    user, token = create_booking_user(db_session)
    event = create_booking_event(db_session, tickets=4, available_seats=4)
    client = booking_client(db_session)
    trigger_suffix = uuid.uuid4().hex
    function_name = f"reject_booking_{trigger_suffix}"
    trigger_name = f"reject_booking_insert_{trigger_suffix}"
    db_session.execute(
        text(
            f"""
            CREATE FUNCTION {function_name}() RETURNS trigger
            LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'forced booking insert failure';
            END;
            $$
            """
        )
    )
    db_session.execute(
        text(
            f"""
            CREATE TRIGGER {trigger_name}
            BEFORE INSERT ON bookings
            FOR EACH ROW EXECUTE FUNCTION {function_name}()
            """
        )
    )
    db_session.commit()

    response = book_tickets(client, event.id, 2, token=token)

    assert response.status_code == 500
    event_model = require_production_module("app.models.event").Event
    booking_model = require_production_module("app.models.booking").Booking
    assert db_session.get(event_model, event.id).available_seats == 4
    assert (
        db_session.query(booking_model).filter_by(user_id=user.id, event_id=event.id).count() == 0
    )


def test_booking_price_uses_decimal_arithmetic(db_session):
    _, token = create_booking_user(db_session)
    event = create_booking_event(
        db_session,
        tickets=3,
        ticket_price=Decimal("0.10"),
    )
    client = booking_client(db_session)

    response = book_tickets(client, event.id, 3, token=token)

    assert response.status_code == 201
    assert response.json()["total_price"] == "0.30"
