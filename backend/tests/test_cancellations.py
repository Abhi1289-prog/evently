from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import create_event_record


@pytest.mark.asyncio
async def test_partial_and_full_cancellation_lifecycle(
    client: AsyncClient, admin_headers: dict, user_headers: dict, db_session: AsyncSession
):
    event = await create_event_record(
        db_session, ticket_price=Decimal("699.00"), seats_available=10
    )
    booking = (
        await client.post(
            f"/api/events/{event.id}/book", headers=user_headers, json={"tickets": 4}
        )
    ).json()

    # Admin changes event price later; existing booking must still use 699.00
    await client.put(
        f"/api/events/{event.id}", headers=admin_headers, json={"ticket_price": "799.00"}
    )

    # Cancel 1 ticket
    c1 = await client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers, json={"tickets": 1}
    )
    assert c1.status_code == 200
    d1 = c1.json()
    assert d1["tickets"] == 4
    assert d1["cancelled_tickets"] == 1
    assert d1["remaining_tickets"] == 3
    assert Decimal(d1["unit_ticket_price"]) == Decimal("699.00")
    assert Decimal(d1["total_price"]) == Decimal("2097.00")
    assert d1["status"] == "confirmed"

    # Cancel 2 more tickets after previous partial cancellation
    c2 = await client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers, json={"tickets": 2}
    )
    assert c2.status_code == 200
    d2 = c2.json()
    assert d2["tickets"] == 4
    assert d2["cancelled_tickets"] == 3
    assert d2["remaining_tickets"] == 1
    assert Decimal(d2["unit_ticket_price"]) == Decimal("699.00")
    assert Decimal(d2["total_price"]) == Decimal("699.00")
    assert d2["status"] == "confirmed"

    # Reject cancelling more than remaining (1)
    too_many = await client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers, json={"tickets": 2}
    )
    assert too_many.status_code == 409

    # Cancel remaining 1 ticket
    c3 = await client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers, json={"tickets": 1}
    )
    assert c3.status_code == 200
    d3 = c3.json()
    assert d3["tickets"] == 4
    assert d3["cancelled_tickets"] == 4
    assert d3["remaining_tickets"] == 0
    assert Decimal(d3["unit_ticket_price"]) == Decimal("699.00")
    assert Decimal(d3["total_price"]) == Decimal("0.00")
    assert d3["status"] == "cancelled"

    # Reject repeated cancellation of already cancelled booking
    repeat = await client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers, json={"tickets": 1}
    )
    assert repeat.status_code == 409

    # Inventory restored to 10
    events = (await client.get("/api/events", headers=user_headers)).json()
    assert events[0]["seats_available"] == 10


@pytest.mark.asyncio
async def test_cannot_cancel_another_users_booking(
    client: AsyncClient,
    user_headers: dict,
    second_user_headers: dict,
    db_session: AsyncSession,
):
    event = await create_event_record(db_session, seats_available=5)
    booking = (
        await client.post(
            f"/api/events/{event.id}/book", headers=user_headers, json={"tickets": 2}
        )
    ).json()

    resp = await client.post(
        f"/api/bookings/{booking['id']}/cancel",
        headers=second_user_headers,
        json={"tickets": 1},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_cannot_cancel_after_event_starts(
    client: AsyncClient, user_headers: dict, db_session: AsyncSession
):
    from datetime import datetime, timedelta, timezone

    event = await create_event_record(db_session, seats_available=5)
    booking = (
        await client.post(
            f"/api/events/{event.id}/book", headers=user_headers, json={"tickets": 2}
        )
    ).json()

    event.date_time = datetime.now(timezone.utc) - timedelta(minutes=5)
    await db_session.commit()

    resp = await client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers, json={"tickets": 1}
    )
    assert resp.status_code == 409
