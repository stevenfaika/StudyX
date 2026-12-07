"""Common/shared Pydantic schemas.

These are the small building blocks (error envelope, pagination, health
response, token envelope) reused across every resource.
"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict


# ---------- Error envelope (matches docs/architecture/api-architecture.md) ----------

class ErrorResponse(BaseModel):
    detail: str
    error_code: str | None = None


# ---------- Generic paginator ----------

T = TypeVar("T")


class PaginatedMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    meta: PaginatedMeta


# ---------- Health / root ----------

class HealthResponse(BaseModel):
    status: str = "ok"
    app_name: str
    version: str
    database_url: str


# ---------- Token envelope ----------

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Generic success acknowledgment ----------

class Acknowledged(BaseModel):
    success: bool = True
    message: str | None = None


# ---------- ORM-to-Pydantic config helper ----------

def _orm_config() -> ConfigDict:
    """Return Pydantic v2 `model_config` for models built from ORM objects."""
    return ConfigDict(from_attributes=True, arbitrary_types_allowed=True)
