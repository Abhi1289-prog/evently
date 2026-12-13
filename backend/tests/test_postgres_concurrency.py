import asyncio
import os
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from tests.conftest import create_event_record

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL", "").startswith("postgresql"),
    reason="Set TEST_DATABASE_URL to a PostgreSQL database to run PostgreSQL integration tests.",
)


@pytest.mark.asyncio
async def test_postgres_check_constraint_rejects_negative_seats(db_session: AsyncSession):
    event = await create_event_record(db_session, event_code="PG-CK-1", seats_available=5)
    event.seats_available = -1
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_postgres_concurrent_last_seat_race(
    client: AsyncClient,
    user_headers: dict,
    second_user_headers: dict,
    db_session: AsyncSession,
):
    event = await create_event_record(
        db_session,
        event_code="PG-RACE-1",
        seats_available=1,
        ticket_price=Decimal("499.00"),
    )
    r1, r2 = await asyncio.gather(
        client.post(f"/api/events/{event.id}/book", headers=user_headers, json={"tickets": 1}),
        client.post(
            f"/api/events/{event.id}/book", headers=second_user_headers, json={"tickets": 1}
        ),
    )
    assert sorted([r1.status_code, r2.status_code]) == [201, 409]
