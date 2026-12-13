import asyncio
import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User, UserRole


async def main():
    email = input("Admin email: ").strip().lower()
    name = input("Admin name: ").strip()
    password = getpass.getpass("Admin password: ")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with SessionLocal() as db:
        existing = await db.scalar(select(User).where(User.email == email))
        if existing:
            print("A user with that email already exists.")
            return
        db.add(
            User(
                name=name,
                email=email,
                password_hash=hash_password(password),
                role=UserRole.ADMIN,
            )
        )
        await db.commit()
        print("Admin account created.")


if __name__ == "__main__":
    asyncio.run(main())
