import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class BookingStatus(str, enum.Enum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("tickets >= 1", name="ck_booking_tickets_positive"),
        CheckConstraint(
            "cancelled_tickets >= 0 AND cancelled_tickets <= tickets",
            name="ck_booking_cancelled_tickets_range",
        ),
        CheckConstraint("unit_ticket_price >= 0", name="ck_booking_unit_price_nonnegative"),
        CheckConstraint("total_price >= 0", name="ck_booking_total_nonnegative"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Original quantity purchased; never decremented during partial or full cancellation.
    tickets: Mapped[int] = mapped_column(nullable=False)
    cancelled_tickets: Mapped[int] = mapped_column(default=0, server_default="0", nullable=False)

    # Snapshot of ticket price at booking time; subsequent event price updates do not mutate it.
    unit_ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    # Remaining active booking total: unit_ticket_price * (tickets - cancelled_tickets)
    total_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    booked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status", values_callable=lambda e: [x.value for x in e]),
        default=BookingStatus.CONFIRMED,
        nullable=False,
        index=True,
    )

    user = relationship("User", back_populates="bookings")
    event = relationship("Event", back_populates="bookings")
