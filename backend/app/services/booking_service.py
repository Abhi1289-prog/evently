from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking, BookingStatus
from app.models.event import Event
from app.models.user import User
from app.services.event_service import utc_aware


async def book_event(db: AsyncSession, event_id: int, tickets: int, user: User) -> Booking:
    event = await db.scalar(select(Event).where(Event.id == event_id))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    now = datetime.now(timezone.utc)
    if utc_aware(event.date_time) <= now:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This event has already started",
        )

    # Atomic conditional update prevents concurrent requests from overselling the last seat(s).
    result = await db.execute(
        update(Event)
        .where(
            Event.id == event_id,
            Event.date_time > now,
            Event.seats_available >= tickets,
        )
        .values(seats_available=Event.seats_available - tickets)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        await db.rollback()
        fresh_event = await db.get(Event, event_id)
        if fresh_event is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
        if utc_aware(fresh_event.date_time) <= now:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This event has already started",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Not enough tickets available",
        )

    unit_price = Decimal(event.ticket_price).quantize(Decimal("0.01"))
    total_price = (unit_price * tickets).quantize(Decimal("0.01"))

    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        tickets=tickets,
        cancelled_tickets=0,
        unit_ticket_price=unit_price,
        total_price=total_price,
        booked_at=now,
        status=BookingStatus.CONFIRMED,
    )
    db.add(booking)
    await db.commit()
    await db.refresh(booking)

    booking.event_name = event.name
    booking.event_date_time = event.date_time
    booking.event_venue = event.venue
    return booking


async def get_user_bookings(db: AsyncSession, user: User) -> list[Booking]:
    result = await db.execute(
        select(Booking, Event.name, Event.date_time, Event.venue)
        .join(Event, Booking.event_id == Event.id)
        .where(Booking.user_id == user.id)
        .order_by(Booking.booked_at.desc())
    )
    output: list[Booking] = []
    for booking, event_name, event_date_time, event_venue in result.all():
        booking.event_name = event_name
        booking.event_date_time = event_date_time
        booking.event_venue = event_venue
        output.append(booking)
    return output


async def cancel_booking(db: AsyncSession, booking_id: int, tickets: int, user: User) -> Booking:
    booking = await db.scalar(
        select(Booking).where(Booking.id == booking_id).with_for_update()
    )
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    if booking.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own booking",
        )

    remaining_tickets = booking.tickets - booking.cancelled_tickets
    if booking.status == BookingStatus.CANCELLED or remaining_tickets <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Booking has already been fully cancelled",
        )
    if tickets > remaining_tickets:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only {remaining_tickets} ticket(s) remain in this booking",
        )

    event = await db.scalar(
        select(Event).where(Event.id == booking.event_id).with_for_update()
    )
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if utc_aware(event.date_time) <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bookings cannot be cancelled after the event starts",
        )

    # Preserve original `tickets` and `unit_ticket_price`; track cumulative `cancelled_tickets`.
    booking.cancelled_tickets += tickets
    new_remaining = booking.tickets - booking.cancelled_tickets
    unit_price = Decimal(booking.unit_ticket_price).quantize(Decimal("0.01"))
    booking.total_price = (unit_price * new_remaining).quantize(Decimal("0.01"))
    if new_remaining == 0:
        booking.status = BookingStatus.CANCELLED

    event.seats_available += tickets
    await db.commit()
    await db.refresh(booking)

    booking.event_name = event.name
    booking.event_date_time = event.date_time
    booking.event_venue = event.venue
    return booking
