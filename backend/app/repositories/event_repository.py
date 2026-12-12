import uuid
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateEventCodeError
from app.models.event import Event, EventCategory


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

    def search(
        self,
        *,
        name: str | None,
        venue: str | None,
        category: EventCategory | None,
        start_date: date | None,
        end_date: date | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        offset: int,
        limit: int,
    ) -> tuple[list[Event], int]:
        filters = []
        if name is not None:
            filters.append(Event.name.ilike(f"%{name}%"))
        if venue is not None:
            filters.append(Event.venue.ilike(f"%{venue}%"))
        if category is not None:
            filters.append(Event.category == category)
        if start_date is not None:
            start = datetime.combine(start_date, time.min, tzinfo=UTC)
            filters.append(Event.event_datetime >= start)
        if end_date is not None:
            end_exclusive = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=UTC)
            filters.append(Event.event_datetime < end_exclusive)
        if min_price is not None:
            filters.append(Event.ticket_price >= min_price)
        if max_price is not None:
            filters.append(Event.ticket_price <= max_price)

        statement_filters = select(Event).where(*filters)
        count_statement = select(func.count()).select_from(Event).where(*filters)
        total = self._session.scalar(count_statement)
        statement = (
            statement_filters.order_by(Event.event_datetime, Event.id)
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

    def update(self, event: Event) -> Event:
        try:
            self._session.commit()
            self._session.refresh(event)
        except IntegrityError:
            self._session.rollback()
            raise
        return event

    def delete(self, event: Event) -> None:
        self._session.delete(event)
        self._session.commit()
