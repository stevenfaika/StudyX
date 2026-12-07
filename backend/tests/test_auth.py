"""Authentication and user tests."""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    import uuid as _uuid
    email = f"reg_{_uuid.uuid4().hex[:8]}@example.com"
    resp = await client.post("/api/auth/register", json={
        "email": email,
        "password": "secret123",
        "display_name": "Freshman",
    })
    assert resp.status_code == 201
    assert "access_token" in resp.json()
    assert resp.json()["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_register_duplicate_email_409(client: AsyncClient):
    email = f"dup_{_email_suffix()}@example.com"
    await client.post("/api/auth/register", json={
        "email": email, "password": "secret123",
    })
    resp = await client.post("/api/auth/register", json={
        "email": email, "password": "other456",
    })
    assert resp.status_code == 409
    assert resp.json()["error_code"] == "AUTH_EMAIL_EXISTS"


@pytest.mark.asyncio
async def test_register_invalid_email_422(client: AsyncClient):
    resp = await client.post("/api/auth/register", json={
        "email": "not-an-email",
        "password": "secret123",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_short_password_422(client: AsyncClient):
    resp = await client.post("/api/auth/register", json={
        "email": f"pw_{_email_suffix()}@example.com",
        "password": "123",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    email = f"login_{_email_suffix()}@example.com"
    await client.post("/api/auth/register", json={
        "email": email, "password": "correct123",
    })
    resp = await client.post("/api/auth/login", json={
        "email": email, "password": "correct123",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password_401(client: AsyncClient):
    email = f"badlogin_{_email_suffix()}@example.com"
    await client.post("/api/auth/register", json={
        "email": email, "password": "correct123",
    })
    resp = await client.post("/api/auth/login", json={
        "email": email, "password": "wrong456",
    })
    assert resp.status_code == 401
    assert resp.json()["error_code"] == "AUTH_CREDENTIALS_INVALID"


@pytest.mark.asyncio
async def test_login_nonexistent_email_401(client: AsyncClient):
    resp = await client.post("/api/auth/login", json={
        "email": "nobody@example.com", "password": "anything",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_protected_endpoint_without_token_401(client: AsyncClient):
    resp = await client.get("/api/users/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_protected_endpoint_with_bogus_token_401(client: AsyncClient):
    resp = await client.get(
        "/api/users/me",
        headers={"Authorization": "Bearer not.a.real.token"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me_with_valid_token(client: AsyncClient, auth_headers):
    resp = await client.get("/api/users/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["display_name"] == "Pytest User"
    assert data["user"]["is_active"] is True


@pytest.mark.asyncio
async def test_update_profile(client: AsyncClient, auth_headers):
    resp = await client.put("/api/users/me", headers=auth_headers, json={
        "daily_study_hours": 6,
        "academic_level": "graduate",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["daily_study_hours"] == 6
    assert data["academic_level"] == "graduate"


def _email_suffix() -> str:
    import uuid as _u
    return _u.uuid4().hex[:8]
