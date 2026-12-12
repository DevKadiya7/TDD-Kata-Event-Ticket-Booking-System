import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateEventCodeError
from app.models.event import Event


class EventRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, event_id: uuid.UUID) -> Event | None:
        return self._session.get(Event, event_id)

    def get_by_event_code(self, event_code: str) -> Event | None:
        statement = select(Event).where(Event.event_code == event_code)
        return self._session.scalar(statement)

    def create(self, event: Event) -> Event:
        self._session.add(event)
        try:
            self._session.commit()
            self._session.refresh(event)
        except IntegrityError as error:
            self._session.rollback()
            diagnostic = getattr(error.orig, "diag", None)
            constraint_name = getattr(diagnostic, "constraint_name", None)
            if constraint_name == "ix_events_event_code":
                raise DuplicateEventCodeError("Event code already exists") from error
            raise
        return event
