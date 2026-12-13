from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, bookings, events
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app.models import Booking, Event, User  # noqa: F401 - register models


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Convenient local bootstrap for development/SQLite; use Alembic migrations in PostgreSQL/prod.
    if settings.environment == "development" and settings.database_url.startswith("sqlite"):
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router, prefix="/api")
app.include_router(events.router, prefix="/api")
app.include_router(bookings.router, prefix="/api")


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
