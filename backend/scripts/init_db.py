"""Dev convenience: create all tables from the SQLAlchemy models.

For a real deployment, generate Alembic migrations from app/db/models.py
instead of relying on create_all (see docs/DATABASE_SCHEMA.md).
"""
import asyncio

from app.db import models  # noqa: F401 — import for side effect: registers tables on Base.metadata
from app.db.base import Base
from app.db.session import engine


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created.")


if __name__ == "__main__":
    asyncio.run(main())
