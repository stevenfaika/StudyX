"""Shared fixtures for the pytest test suite.

Uses a separate SQLite in-memory database so tests never touch the real DB.
Each test function gets its own tables — fully isolated.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.base import Base
from app.main import app as fastapi_app


# Test DB — in-memory SQLite, unique per test session run.
# Using file-backed :memory: with a dedicated engine keeps connections safe
# under pytest-asyncio's event loop.
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def db_session() -> AsyncSession:
    """Fresh DB engine + session + tables per test function."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            # Clean up tables so the next test starts truly fresh.
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
            await engine.dispose()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncClient:
    """HTTP test client with the dependency overridden to use our test DB."""
    from app.database.connection import get_db

    async def _get_db_override():
        yield db_session

    fastapi_app.dependency_overrides[get_db] = _get_db_override
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
async def auth_headers(client: AsyncClient) -> dict[str, str]:
    """Register + login a fresh user and return Bearer headers."""
    import uuid
    email = f"pytest_{uuid.uuid4().hex[:10]}@example.com"

    await client.post("/api/auth/register", json={
        "email": email,
        "password": "pw123456",
        "display_name": "Pytest User",
    })
    resp = await client.post("/api/auth/login", json={
        "email": email,
        "password": "pw123456",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
