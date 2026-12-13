import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.booking import Booking, BookingStatus
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository


class BookingService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._bookings = BookingRepository(session)
        self._events = EventRepository(session)

    def create_booking(
        self,
        *,
        user_id: uuid.UUID,
        event_id: uuid.UUID,
        tickets: int,
    ) -> Booking:
        try:
            ticket_price = self._events.reserve_for_booking(
                event_id=event_id,
                tickets=tickets,
                now=datetime.now(UTC),
            )
            booking = Booking(
                user_id=user_id,
                event_id=event_id,
                tickets=tickets,
                total_price=Decimal(ticket_price) * tickets,
                status=BookingStatus.CONFIRMED,
            )
            self._bookings.add(booking)
            self._session.commit()
            self._session.refresh(booking)
        except Exception:
            self._session.rollback()
            raise
        return booking
