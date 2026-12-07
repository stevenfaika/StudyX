"""Data access for ``agent_memories`` — every query is user-scoped."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.memory.models import AgentMemory


class MemoryRepository:
    """All methods require ``user_id`` and filter on it; no unscoped reads."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------
    async def list_for_user(
        self,
        user_id: int,
        *,
        memory_type: str | None = None,
        q: str | None = None,
        enabled_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AgentMemory], int]:
        conditions = [AgentMemory.user_id == user_id]
        if memory_type:
            conditions.append(AgentMemory.memory_type == memory_type)
        if enabled_only:
            conditions.append(AgentMemory.enabled.is_(True))
        if q and q.strip():
            pattern = f"%{q.strip()}%"
            conditions.append(
                or_(
                    AgentMemory.content.ilike(pattern),
                    AgentMemory.subject.ilike(pattern),
                    AgentMemory.topic_tags.ilike(pattern),
                )
            )

        base = select(AgentMemory).where(*conditions)
        count_stmt = select(func.count()).select_from(base.subquery())
        total = int((await self.db.execute(count_stmt)).scalar_one() or 0)
        stmt = (
            base.order_by(AgentMemory.importance.desc(), AgentMemory.updated_at.desc(), AgentMemory.id.desc())
            .offset((max(page, 1) - 1) * page_size)
            .limit(max(1, min(page_size, 100)))
        )
        rows = (await self.db.execute(stmt)).scalars().all()
        return list(rows), total

    async def get_owned(self, user_id: int, memory_id: int) -> AgentMemory | None:
        stmt = select(AgentMemory).where(
            AgentMemory.id == memory_id, AgentMemory.user_id == user_id
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_candidates(self, user_id: int, *, limit: int = 300) -> list[AgentMemory]:
        """Recent enabled memories for retrieval scoring."""
        stmt = (
            select(AgentMemory)
            .where(AgentMemory.user_id == user_id, AgentMemory.enabled.is_(True))
            .order_by(AgentMemory.updated_at.desc(), AgentMemory.importance.desc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def count_for_user(self, user_id: int) -> int:
        stmt = select(func.count()).select_from(AgentMemory).where(AgentMemory.user_id == user_id)
        return int((await self.db.execute(stmt)).scalar_one() or 0)

    async def find_duplicate(
        self, user_id: int, *, memory_type: str, content: str
    ) -> AgentMemory | None:
        stmt = (
            select(AgentMemory)
            .where(
                AgentMemory.user_id == user_id,
                AgentMemory.memory_type == memory_type,
                func.lower(AgentMemory.content) == content.casefold(),
            )
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------
    async def create(
        self,
        user_id: int,
        *,
        memory_type: str,
        content: str,
        subject: str,
        topic_tags: str,
        importance: float,
        source: str,
        source_type: str | None = None,
        source_id: int | None = None,
    ) -> AgentMemory:
        row = AgentMemory(
            user_id=user_id,
            memory_type=memory_type,
            category=memory_type,
            content=content,
            subject=subject,
            topic_tags=topic_tags,
            importance=importance,
            source=source,
            source_type=source_type,
            source_id=source_id,
        )
        self.db.add(row)
        await self.db.flush()
        # Server defaults (created_at) must be loaded before Pydantic reads them.
        await self.db.refresh(row)
        return row

    async def delete_row(self, row: AgentMemory) -> None:
        await self.db.delete(row)

    async def clear(self, user_id: int) -> int:
        result = await self.db.execute(
            delete(AgentMemory).where(AgentMemory.user_id == user_id)
        )
        return int(result.rowcount or 0)

    async def touch(self, row: AgentMemory) -> None:
        row.last_used_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def oldest_lowest(self, user_id: int, limit: int = 1) -> list[AgentMemory]:
        stmt = (
            select(AgentMemory)
            .where(AgentMemory.user_id == user_id)
            .order_by(AgentMemory.importance.asc(), AgentMemory.updated_at.asc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars().all())
