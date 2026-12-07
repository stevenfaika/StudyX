"""Database engine, session factory, and initialization helpers.

Uses SQLAlchemy 2.0 async engine with aiosqlite. SQLite + aiosqlite does not
require any explicit pool configuration for our single-user workload.
"""
from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings
from app.database.base import Base

settings = get_settings()


def _build_engine(database_url: str | None = None) -> AsyncEngine:
    """Build an async SQLAlchemy engine for the given URL (or settings default)."""
    url = database_url or settings.DATABASE_URL
    if url.startswith("sqlite"):
        # A fresh checkout has no data/ directory (it is gitignored), and SQLite
        # cannot create missing parent directories itself.
        database = make_url(url).database
        if database and database != ":memory:":
            Path(database).expanduser().parent.mkdir(parents=True, exist_ok=True)
    # SQLite has no native async driver — use aiosqlite as the async wrapper.
    # connect_args={"check_same_thread": False} is only needed for sync sqlite3.
    return create_async_engine(
        url,
        echo=settings.APP_ENV == "development",
        future=True,
    )


# Module-level engine and session factory — built once on import.
engine: AsyncEngine = _build_engine()
AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency — yields an AsyncSession and closes it after use."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db(database_url: str | None = None) -> None:
    """Create all tables defined on ``Base`` using the given (or default) engine.

    Idempotent — safe to call on every startup.
    """
    # Import every model so SQLAlchemy sees them before create_all.
    from app import models  # noqa: F401 (import side-effects)

    target_engine = _build_engine(database_url)
    async with target_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Step 9: add memory/personalization columns to pre-existing databases.
        from app.database.migrations import migrate_schema

        await migrate_schema(conn)

    # Also update the module-level engine if a custom URL was passed.
    if database_url is not None:
        global engine
        engine = target_engine
