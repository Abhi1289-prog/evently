import os
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.event import Event
from app.models.user import User, UserRole

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "sqlite+aiosqlite:///./test_ticket_booking.db")


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(TEST_DB_URL, pool_pre_ping=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    async with session_factory() as session:
        yield session

    app.dependency_overrides.clear()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

    if TEST_DB_URL.startswith("sqlite") and os.path.exists("./test_ticket_booking.db"):
        os.remove("./test_ticket_booking.db")


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(
        name="Admin User",
        email="admin@evently.test",
        password_hash=hash_password("AdminPass123"),
        role=UserRole.ADMIN,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def normal_user(db_session: AsyncSession) -> User:
    user = User(
        name="Normal User",
        email="user@evently.test",
        password_hash=hash_password("UserPass123"),
        role=UserRole.USER,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def second_user(db_session: AsyncSession) -> User:
    user = User(
        name="Second User",
        email="user2@evently.test",
        password_hash=hash_password("UserPass123"),
        role=UserRole.USER,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def admin_headers(admin_user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(admin_user)}"}


@pytest.fixture
def user_headers(normal_user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(normal_user)}"}


@pytest.fixture
def second_user_headers(second_user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(second_user)}"}


async def create_event_record(
    db_session: AsyncSession,
    *,
    event_code: str = "EVT-100",
    name: str = "Indie Rock Night",
    venue: str = "Bangalore Palace",
    category: str = "concert",
    days_ahead: int = 10,
    ticket_price: Decimal = Decimal("699.00"),
    seats_available: int = 10,
) -> Event:
    event = Event(
        event_code=event_code,
        name=name,
        venue=venue,
        category=category,
        date_time=datetime.now(timezone.utc) + timedelta(days=days_ahead),
        ticket_price=ticket_price,
        total_seats=seats_available,
        seats_available=seats_available,
        description="Live showcase",
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)
    return event
