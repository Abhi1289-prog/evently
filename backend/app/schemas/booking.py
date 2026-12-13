from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field


class BookRequest(BaseModel):
    tickets: int = Field(ge=1)


class CancelRequest(BaseModel):
    tickets: int = Field(ge=1, description="Number of remaining tickets to cancel")


class AddSeatsRequest(BaseModel):
    seats: int = Field(ge=1)


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    tickets: int  # Original quantity purchased
    cancelled_tickets: int = 0
    unit_ticket_price: Decimal
    total_price: Decimal  # Remaining active total = unit_ticket_price * remaining_tickets
    booked_at: datetime
    status: str
    event_name: str | None = None
    event_date_time: datetime | None = None
    event_venue: str | None = None

    @computed_field
    @property
    def remaining_tickets(self) -> int:
        return self.tickets - self.cancelled_tickets
