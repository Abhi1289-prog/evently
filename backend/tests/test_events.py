from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import create_event_record


@pytest.mark.asyncio
async def test_admin_create_event_normalizes_category(client: AsyncClient, admin_headers: dict):
    future = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    resp = await client.post(
        "/api/events",
        headers=admin_headers,
        json={
            "event_code": "BLR-2026",
            "name": "Bangalore Jazz Fest",
            "venue": "Indiranagar Club, Bangalore",
            "category": "  Live   Jazz ",
            "date_time": future,
            "ticket_price": "999.00",
            "seats_available": 50,
            "description": "Evening jazz",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["category"] == "live jazz"
    assert data["total_seats"] == 50
    assert data["seats_available"] == 50


@pytest.mark.asyncio
async def test_normal_user_cannot_create_update_delete_or_add_seats(
    client: AsyncClient, user_headers: dict, db_session: AsyncSession
):
    event = await create_event_record(db_session)
    future = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()

    r_create = await client.post(
        "/api/events",
        headers=user_headers,
        json={
            "event_code": "USR-1",
            "name": "Unauthorized Event",
            "venue": "Venue",
            "category": "concert",
            "date_time": future,
            "ticket_price": "100.00",
            "seats_available": 10,
        },
    )
    assert r_create.status_code == 403

    r_update = await client.put(
        f"/api/events/{event.id}", headers=user_headers, json={"name": "Hacked"}
    )
    assert r_update.status_code == 403

    r_delete = await client.delete(f"/api/events/{event.id}", headers=user_headers)
    assert r_delete.status_code == 403

    r_seats = await client.post(
        f"/api/events/{event.id}/add-seats", headers=user_headers, json={"seats": 10}
    )
    assert r_seats.status_code == 403


@pytest.mark.asyncio
async def test_duplicate_event_code_rejected(client: AsyncClient, admin_headers: dict):
    future = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    payload = {
        "event_code": "DUP-CODE",
        "name": "Event One",
        "venue": "Bangalore",
        "category": "concert",
        "date_time": future,
        "ticket_price": "500.00",
        "seats_available": 20,
    }
    assert (await client.post("/api/events", headers=admin_headers, json=payload)).status_code == 201
    dup = await client.post("/api/events", headers=admin_headers, json=payload)
    assert dup.status_code == 409


@pytest.mark.asyncio
async def test_invalid_price_seats_and_past_date_rejected(
    client: AsyncClient, admin_headers: dict
):
    future = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()

    bad_price = await client.post(
        "/api/events",
        headers=admin_headers,
        json={
            "event_code": "BAD-1",
            "name": "Bad Price",
            "venue": "Venue",
            "category": "concert",
            "date_time": future,
            "ticket_price": "-10.00",
            "seats_available": 10,
        },
    )
    assert bad_price.status_code == 422

    bad_seats = await client.post(
        "/api/events",
        headers=admin_headers,
        json={
            "event_code": "BAD-2",
            "name": "Bad Seats",
            "venue": "Venue",
            "category": "concert",
            "date_time": future,
            "ticket_price": "100.00",
            "seats_available": -5,
        },
    )
    assert bad_seats.status_code == 422

    past_event = await client.post(
        "/api/events",
        headers=admin_headers,
        json={
            "event_code": "BAD-3",
            "name": "Past Event",
            "venue": "Venue",
            "category": "concert",
            "date_time": past,
            "ticket_price": "100.00",
            "seats_available": 10,
        },
    )
    assert past_event.status_code == 422


@pytest.mark.asyncio
async def test_update_delete_and_add_seats(
    client: AsyncClient, admin_headers: dict, db_session: AsyncSession
):
    event = await create_event_record(db_session, seats_available=20)

    upd = await client.put(
        f"/api/events/{event.id}",
        headers=admin_headers,
        json={"name": "Updated Rock Night", "ticket_price": "799.00"},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Updated Rock Night"
    assert Decimal(upd.json()["ticket_price"]) == Decimal("799.00")

    added = await client.post(
        f"/api/events/{event.id}/add-seats",
        headers=admin_headers,
        json={"seats": 15},
    )
    assert added.status_code == 200
    assert added.json()["seats_available"] == 35
    assert added.json()["total_seats"] == 35

    deleted = await client.delete(f"/api/events/{event.id}", headers=admin_headers)
    assert deleted.status_code == 204


@pytest.mark.asyncio
async def test_search_filters_and_dynamic_categories(
    client: AsyncClient, user_headers: dict, db_session: AsyncSession
):
    await create_event_record(
        db_session,
        event_code="C-BLR",
        name="Sunburn Arena",
        venue="Bangalore Grounds",
        category="concert",
        days_ahead=5,
        ticket_price=Decimal("1200.00"),
    )
    await create_event_record(
        db_session,
        event_code="W-BLR",
        name="AI Workshop",
        venue="Bangalore Tech Park",
        category="workshop",
        days_ahead=15,
        ticket_price=Decimal("400.00"),
    )
    await create_event_record(
        db_session,
        event_code="PAST-1",
        name="Old Concert",
        venue="Bangalore",
        category="concert",
        days_ahead=-2,
        ticket_price=Decimal("500.00"),
    )

    cats = await client.get("/api/events/categories", headers=user_headers)
    assert cats.status_code == 200
    assert cats.json() == ["concert", "workshop"]

    start = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    end = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
    res = await client.get(
        "/api/events/search",
        headers=user_headers,
        params={
            "name": "Sunburn",
            "venue": "Bangalore",
            "category": "  CONCERT ",
            "start_date": start,
            "end_date": end,
            "min_price": "1000",
            "max_price": "1500",
        },
    )
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1
    assert items[0]["event_code"] == "C-BLR"
