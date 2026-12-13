import re
from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def normalize_category(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value.strip()).lower()
    if len(cleaned) < 2:
        raise ValueError("Category must be at least 2 characters")
    return cleaned


class EventCreate(BaseModel):
    event_code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=255)
    venue: str = Field(min_length=2, max_length=255)
    category: str = Field(min_length=2, max_length=50)
    date_time: datetime
    ticket_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats_available: int = Field(ge=0)
    total_seats: int | None = Field(default=None, ge=0)
    description: str | None = None

    @field_validator("event_code", "name", "venue")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("This field must contain at least 2 non-whitespace characters")
        return value

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        return normalize_category(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("date_time")
    @classmethod
    def require_future_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("date_time must include a timezone, for example 2030-05-01T10:00:00Z")
        if value <= datetime.now(timezone.utc):
            raise ValueError("Event date_time must be in the future")
        return value

    @model_validator(mode="after")
    def sync_total_seats(self) -> "EventCreate":
        if self.total_seats is None:
            self.total_seats = self.seats_available
        elif self.seats_available > self.total_seats:
            raise ValueError("seats_available cannot exceed total_seats")
        return self


class EventUpdate(BaseModel):
    event_code: str | None = Field(default=None, min_length=2, max_length=50)
    name: str | None = Field(default=None, min_length=2, max_length=255)
    venue: str | None = Field(default=None, min_length=2, max_length=255)
    category: str | None = Field(default=None, min_length=2, max_length=50)
    date_time: datetime | None = None
    ticket_price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    seats_available: int | None = Field(default=None, ge=0)
    total_seats: int | None = Field(default=None, ge=0)
    description: str | None = None

    @field_validator("event_code", "name", "venue")
    @classmethod
    def strip_text_if_present(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if len(value) < 2:
            raise ValueError("This field must contain at least 2 non-whitespace characters")
        return value

    @field_validator("category")
    @classmethod
    def clean_category_if_present(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_category(value)

    @field_validator("description")
    @classmethod
    def clean_description_if_present(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("date_time")
    @classmethod
    def require_future_timezone_if_present(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("date_time must include a timezone")
            if value <= datetime.now(timezone.utc):
                raise ValueError("Event date_time must be in the future")
        return value


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    total_seats: int
    seats_available: int
    description: str | None
    created_at: datetime
    updated_at: datetime
