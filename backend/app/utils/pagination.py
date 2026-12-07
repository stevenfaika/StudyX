"""Generic pagination helpers shared across list endpoints."""
from __future__ import annotations

from typing import Any, Sequence

from app.schemas.common import PaginatedMeta, PaginatedResponse


def compute_pagination(total: int, page: int, page_size: int) -> PaginatedMeta:
    page = max(page, 1)
    page_size = max(1, min(page_size, 100))
    total_pages = ((total + page_size - 1) // page_size) if total else 0
    return PaginatedMeta(
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


def paginate(items: Sequence[Any], total: int, page: int, page_size: int) -> PaginatedResponse:
    meta = compute_pagination(total, page, page_size)
    return PaginatedResponse(items=list(items), meta=meta)
