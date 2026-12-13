from sqlalchemy.orm import Session

from app.models.booking import Booking


class BookingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, booking: Booking) -> Booking:
        self._session.add(booking)
        return booking
