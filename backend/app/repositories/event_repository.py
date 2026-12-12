import uuid
from datetime import datetime

from sqlalchemy import func, select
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

    def list_upcoming(
        self,
        *,
        now: datetime,
        offset: int,
        limit: int,
    ) -> tuple[list[Event], int]:
        filters = Event.event_datetime >= now
        total = self._session.scalar(select(func.count()).select_from(Event).where(filters))
        statement = (
            select(Event)
            .where(filters)
            .order_by(Event.event_datetime, Event.id)
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(statement)), total or 0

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
