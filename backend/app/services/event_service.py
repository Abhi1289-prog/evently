from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking
from app.models.event import Event
from app.schemas.event import EventCreate, EventUpdate, normalize_category


def utc_aware(value: datetime) -> datetime:
    """Normalize naive datetimes (e.g. from SQLite) to UTC-aware datetimes."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


async def create_event(db: AsyncSession, payload: EventCreate) -> Event:
    event = Event(**payload.model_dump())
    db.add(event)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        )
    await db.refresh(event)
    return event


async def list_upcoming_events(db: AsyncSession, skip: int, limit: int) -> list[Event]:
    now = datetime.now(timezone.utc)
    result = await db.scalars(
        select(Event)
        .where(Event.date_time > now)
        .order_by(Event.date_time)
        .offset(skip)
        .limit(limit)
    )
    return list(result.all())


async def list_event_categories(db: AsyncSession) -> list[str]:
    now = datetime.now(timezone.utc)
    result = await db.scalars(
        select(Event.category)
        .where(Event.date_time > now)
        .distinct()
        .order_by(Event.category)
    )
    return list(result.all())


async def search_events(
    db: AsyncSession,
    *,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Event]:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_date must be before or equal to end_date",
        )
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="min_price must be less than or equal to max_price",
        )

    conditions = [Event.date_time > datetime.now(timezone.utc)]
    if name and name.strip():
        conditions.append(Event.name.ilike(f"%{name.strip()}%"))
    if venue and venue.strip():
        conditions.append(Event.venue.ilike(f"%{venue.strip()}%"))
    if category and category.strip():
        normalized = normalize_category(category)
        conditions.append(func.lower(Event.category) == normalized)
    if start_date:
        conditions.append(Event.date_time >= start_date)
    if end_date:
        conditions.append(Event.date_time <= end_date)
    if min_price is not None:
        conditions.append(Event.ticket_price >= min_price)
    if max_price is not None:
        conditions.append(Event.ticket_price <= max_price)

    result = await db.scalars(
        select(Event)
        .where(and_(*conditions))
        .order_by(Event.date_time)
        .offset(skip)
        .limit(limit)
    )
    return list(result.all())


async def update_event(db: AsyncSession, event_id: int, payload: EventUpdate) -> Event:
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    updates = payload.model_dump(exclude_unset=True)
    new_seats_available = updates.get("seats_available", event.seats_available)
    new_total_seats = updates.get("total_seats", event.total_seats)

    # Keep total_seats >= seats_available when only seats_available is increased via edit.
    if "seats_available" in updates and "total_seats" not in updates:
        if new_seats_available > new_total_seats:
            updates["total_seats"] = new_seats_available
            new_total_seats = new_seats_available

    if new_seats_available > new_total_seats:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="seats_available cannot exceed total_seats",
        )

    for key, value in updates.items():
        setattr(event, key, value)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        )
    await db.refresh(event)
    return event


async def delete_event(db: AsyncSession, event_id: int) -> None:
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if utc_aware(event.date_time) <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Past or started events cannot be deleted",
        )
    booking_exists = await db.scalar(
        select(Booking.id).where(Booking.event_id == event_id).limit(1)
    )
    if booking_exists is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Events with booking history cannot be deleted",
        )
    await db.delete(event)
    await db.commit()


async def add_seats(db: AsyncSession, event_id: int, seats: int) -> Event:
    event = await db.scalar(select(Event).where(Event.id == event_id).with_for_update())
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if utc_aware(event.date_time) <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot add seats to a past or started event",
        )
    event.seats_available += seats
    event.total_seats += seats
    await db.commit()
    await db.refresh(event)
    return event
