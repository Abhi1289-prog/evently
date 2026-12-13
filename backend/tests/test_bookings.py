import asyncio
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import create_event_record


@pytest.mark.asyncio
async def test_booking_stores_unit_price_total_price_and_reduces_inventory(
    client: AsyncClient, user_headers: dict, db_session: AsyncSession
):
    event = await create_event_record(
        db_session, ticket_price=Decimal("699.00"), seats_available=10
    )
    resp = await client.post(
        f"/api/events/{event.id}/book",
        headers=user_headers,
        json={"tickets": 4},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["tickets"] == 4
    assert data["cancelled_tickets"] == 0
    assert data["remaining_tickets"] == 4
    assert Decimal(data["unit_ticket_price"]) == Decimal("699.00")
    assert Decimal(data["total_price"]) == Decimal("2796.00")
    assert data["status"] == "confirmed"

    events = (await client.get("/api/events", headers=user_headers)).json()
    assert events[0]["seats_available"] == 6


@pytest.mark.asyncio
async def test_booking_retains_original_unit_price_after_event_price_change(
    client: AsyncClient, admin_headers: dict, user_headers: dict, db_session: AsyncSession
):
    event = await create_event_record(
        db_session, ticket_price=Decimal("699.00"), seats_available=10
    )
    booked = (
        await client.post(
            f"/api/events/{event.id}/book",
            headers=user_headers,
            json={"tickets": 4},
        )
    ).json()

    # Admin raises ticket price to 799
    upd = await client.put(
        f"/api/events/{event.id}",
        headers=admin_headers,
        json={"ticket_price": "799.00"},
    )
    assert upd.status_code == 200

    my_bookings = (await client.get("/api/bookings/me", headers=user_headers)).json()
    assert len(my_bookings) == 1
    assert my_bookings[0]["id"] == booked["id"]
    assert Decimal(my_bookings[0]["unit_ticket_price"]) == Decimal("699.00")
    assert Decimal(my_bookings[0]["total_price"]) == Decimal("2796.00")


@pytest.mark.asyncio
async def test_booking_validation_and_past_event_rejected(
    client: AsyncClient, user_headers: dict, db_session: AsyncSession
):
    event = await create_event_record(db_session, seats_available=2)
    past_event = await create_event_record(db_session, event_code="PAST-2", days_ahead=-1)

    bad_qty = await client.post(
        f"/api/events/{event.id}/book", headers=user_headers, json={"tickets": 0}
    )
    assert bad_qty.status_code == 422

    too_many = await client.post(
        f"/api/events/{event.id}/book", headers=user_headers, json={"tickets": 3}
    )
    assert too_many.status_code == 409

    past = await client.post(
        f"/api/events/{past_event.id}/book", headers=user_headers, json={"tickets": 1}
    )
    assert past.status_code == 409


@pytest.mark.asyncio
async def test_concurrent_booking_for_last_seat_prevents_overbooking(
    client: AsyncClient,
    user_headers: dict,
    second_user_headers: dict,
    db_session: AsyncSession,
):
    event = await create_event_record(db_session, event_code="LAST-1", seats_available=1)

    r1, r2 = await asyncio.gather(
        client.post(f"/api/events/{event.id}/book", headers=user_headers, json={"tickets": 1}),
        client.post(
            f"/api/events/{event.id}/book", headers=second_user_headers, json={"tickets": 1}
        ),
    )
    statuses = sorted([r1.status_code, r2.status_code])
    assert statuses == [201, 409]

    events = (await client.get("/api/events", headers=user_headers)).json()
    assert events[0]["seats_available"] == 0
