import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.event import EventCategory


class EventCreate(BaseModel):
    event_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    venue: str = Field(min_length=1, max_length=255)
    category: EventCategory
    event_datetime: datetime
    ticket_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    total_seats: int = Field(gt=0)
    available_seats: int = Field(ge=0)

    @field_validator("event_code", "name", "venue")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Value must not be blank")
        return normalized

    @field_validator("event_datetime")
    @classmethod
    def require_timezone_aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Event datetime must include a timezone")
        return value

    @model_validator(mode="after")
    def available_seats_within_total(self) -> "EventCreate":
        if self.available_seats > self.total_seats:
            raise ValueError("Available seats cannot exceed total seats")
        return self


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_code: str
    name: str
    venue: str
    category: EventCategory
    event_datetime: datetime
    ticket_price: Decimal
    total_seats: int
    available_seats: int
    created_at: datetime
    updated_at: datetime


class EventPage(BaseModel):
    items: list[EventResponse]
    total: int
    page: int
    page_size: int
