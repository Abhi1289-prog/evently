from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.booking import BookingRead, BookRequest, CancelRequest
from app.services import booking_service

router = APIRouter(tags=["Bookings"])


@router.post(
    "/events/{event_id}/book",
    response_model=BookingRead,
    status_code=status.HTTP_201_CREATED,
)
async def book_event(
    event_id: int,
    payload: BookRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return await booking_service.book_event(db, event_id, payload.tickets, user)


@router.get("/bookings/me", response_model=list[BookingRead])
async def my_bookings(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return await booking_service.get_user_bookings(db, user)


@router.post("/bookings/{booking_id}/cancel", response_model=BookingRead)
async def cancel_booking(
    booking_id: int,
    payload: CancelRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return await booking_service.cancel_booking(db, booking_id, payload.tickets, user)
