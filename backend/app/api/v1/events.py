from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_role
from app.core.exceptions import DuplicateEventCodeError
from app.db.session import get_db
from app.models.event import Event
from app.models.user import Role, User
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventResponse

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
    except DuplicateEventCodeError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An event with this code already exists",
        ) from error
    return EventResponse.model_validate(created)
