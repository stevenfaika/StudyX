"""Application startup + health + root tests."""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "StudyX"
    assert "sqlite" in data["database_url"]


@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    resp = await client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["app"] == "StudyX"
    assert "version" in data
    assert "/docs" in data["docs"]


@pytest.mark.asyncio
async def test_openapi_docs_accessible(client: AsyncClient):
    resp = await client.get("/openapi.json")
    assert resp.status_code == 200
    assert "StudyX" in resp.json()["info"]["title"]


@pytest.mark.asyncio
async def test_swagger_docs_html(client: AsyncClient):
    resp = await client.get("/docs")
    # FastAPI serves Swagger UI as HTML — 200 with HTML content.
    assert resp.status_code == 200
    assert "swagger" in resp.text.lower() or "openapi" in resp.text.lower()
