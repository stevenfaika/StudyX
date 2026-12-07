"""Step 9 memory + personalization API.

All routes require a bearer token and derive the student id from it. Response
bodies never include another student's memories.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.memory.schemas import (
    MemoryClearResponse,
    MemoryCreateRequest,
    MemoryResponse,
    MemorySettingsResponse,
    MemorySettingsUpdateRequest,
    MemoryUpdateRequest,
)
from app.agent.memory.service import MemoryService
from app.database.connection import get_db
from app.models import User
from app.routers.deps import get_current_user

router = APIRouter(prefix="/api/v1/memory", tags=["memory"])


# NOTE: "/settings" must be declared before "/{memory_id}" so it is not
# captured as an integer path parameter.
@router.get("/settings", response_model=MemorySettingsResponse)
async def get_memory_settings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MemorySettingsResponse:
    return await MemoryService(db, current_user.id).get_settings()


@router.patch("/settings", response_model=MemorySettingsResponse)
async def update_memory_settings(
    body: MemorySettingsUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MemorySettingsResponse:
    return await MemoryService(db, current_user.id).update_settings(body.personalization_enabled)


@router.get("")
async def list_memories(
    memory_type: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await MemoryService(db, current_user.id).list(
        memory_type=memory_type, q=q, page=page, page_size=page_size
    )


@router.post("", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
async def create_memory(
    body: MemoryCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MemoryResponse:
    return await MemoryService(db, current_user.id).create(body, source="manual")


@router.patch("/{memory_id}", response_model=MemoryResponse)
async def update_memory(
    memory_id: int,
    body: MemoryUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MemoryResponse:
    return await MemoryService(db, current_user.id).update(memory_id, body)


@router.delete("/{memory_id}", response_model=MemoryClearResponse)
async def delete_memory(
    memory_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MemoryClearResponse:
    await MemoryService(db, current_user.id).delete(memory_id)
    return MemoryClearResponse(deleted=1)


@router.delete("", response_model=MemoryClearResponse)
async def clear_memories(
    confirm: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MemoryClearResponse:
    if not confirm:
        from app.utils.errors import bad_request

        raise bad_request(
            "Clearing all memories requires confirm=true.",
            error_code="MEMORY_CLEAR_UNCONFIRMED",
        )
    deleted = await MemoryService(db, current_user.id).clear()
    return MemoryClearResponse(deleted=deleted)
