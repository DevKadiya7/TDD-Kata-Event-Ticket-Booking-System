import logging
import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_role
from app.core.exceptions import (
    EventAlreadyStartedError,
    EventNotFoundError,
    InsufficientSeatsError,
)
from app.db.session import get_db
from app.models.event import Event
from app.models.user import Role, User
from app.repositories.event_repository import EventRepository
from app.schemas.booking import BookingCreate, BookingResponse
from app.schemas.event import EventCreate, EventPage, EventResponse, EventSearch, EventUpdate
from app.services.booking_service import BookingService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Authentication required"},
        status.HTTP_403_FORBIDDEN: {"description": "Administrator role required"},
        status.HTTP_409_CONFLICT: {"description": "Event code already exists"},
    },
)
def create_event(
    request: EventCreate,
    session: Annotated[Session, Depends(get_db)],
    _admin: Annotated[User, Depends(require_role(Role.ADMIN))],
) -> EventResponse:
    event = Event(**request.model_dump())
    try:
        created = EventRepository(session).create(event)
    except IntegrityError as error:
        diagnostic = getattr(error.orig, "diag", None)
        if getattr(diagnostic, "constraint_name", None) == "ix_events_event_code":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An event with this code already exists",
            ) from error
        raise
    return EventResponse.model_validate(created)


@router.post(
    "/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Authentication required"},
        status.HTTP_404_NOT_FOUND: {"description": "Event not found"},
        status.HTTP_409_CONFLICT: {
            "description": "Event has started or has insufficient available seats"
        },
    },
)
def create_booking(
    event_id: uuid.UUID,
    request: BookingCreate,
    session: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> BookingResponse:
    try:
        booking = BookingService(session).create_booking(
            user_id=current_user.id,
            event_id=event_id,
            tickets=request.tickets,
        )
    except EventNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        ) from error
    except EventAlreadyStartedError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event has already started",
        ) from error
    except InsufficientSeatsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Not enough seats available",
        ) from error
    except SQLAlchemyError as error:
        logger.exception("Booking request failed due to a database error")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        ) from error
    return BookingResponse.model_validate(booking)


@router.get("", response_model=EventPage)
def list_upcoming_events(
    session: Annotated[Session, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> EventPage:
    events, total = EventRepository(session).list_upcoming(
        now=datetime.now(UTC),
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return EventPage(
        items=[EventResponse.model_validate(event) for event in events],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/search", response_model=EventPage)
def search_events(
    session: Annotated[Session, Depends(get_db)],
    filters: Annotated[EventSearch, Query()],
) -> EventPage:
    events, total = EventRepository(session).search(
        name=filters.name,
        venue=filters.venue,
        category=filters.category,
        start_date=filters.start_date,
        end_date=filters.end_date,
        min_price=filters.min_price,
        max_price=filters.max_price,
        offset=(filters.page - 1) * filters.page_size,
        limit=filters.page_size,
    )
    return EventPage(
        items=[EventResponse.model_validate(event) for event in events],
        total=total,
        page=filters.page,
        page_size=filters.page_size,
    )


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
) -> EventResponse:
    event = EventRepository(session).get_by_id(event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    return EventResponse.model_validate(event)


@router.patch(
    "/{event_id}",
    response_model=EventResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Authentication required"},
        status.HTTP_403_FORBIDDEN: {"description": "Administrator role required"},
        status.HTTP_404_NOT_FOUND: {"description": "Event not found"},
    },
)
def update_event(
    event_id: uuid.UUID,
    request: EventUpdate,
    session: Annotated[Session, Depends(get_db)],
    _admin: Annotated[User, Depends(require_role(Role.ADMIN))],
) -> EventResponse:
    repository = EventRepository(session)
    event = repository.get_by_id(event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    updates = request.model_dump(exclude_unset=True)
    complete_event = {
        "event_code": event.event_code,
        "name": event.name,
        "venue": event.venue,
        "category": event.category,
        "event_datetime": event.event_datetime,
        "ticket_price": event.ticket_price,
        "total_seats": event.total_seats,
        "available_seats": event.available_seats,
        **updates,
    }
    try:
        validated = EventCreate(**complete_event)
    except ValidationError as error:
        raise RequestValidationError(error.errors()) from error
    for field, value in validated.model_dump().items():
        if field != "event_code":
            setattr(event, field, value)
    updated = repository.update(event)
    return EventResponse.model_validate(updated)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Authentication required"},
        status.HTTP_403_FORBIDDEN: {"description": "Administrator role required"},
        status.HTTP_404_NOT_FOUND: {"description": "Event not found"},
    },
)
def delete_event(
    event_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    _admin: Annotated[User, Depends(require_role(Role.ADMIN))],
) -> Response:
    repository = EventRepository(session)
    event = repository.get_by_id(event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    repository.delete(event)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
