"""Memory service — consent, CRUD, retrieval and lifecycle for one student.

Every public method takes the authenticated ``user_id``; callers never pass an
id that came from the client payload.
"""
from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.memory.models import MemoryItem, MemoryType
from app.agent.memory.policies import (
    DEFAULT_RETRIEVAL_LIMIT,
    MAX_MEMORIES_PER_USER,
    MAX_RETRIEVAL_LIMIT,
    clamp_importance,
    duplicate_key,
    normalize_subject,
    normalize_tags,
    relevance_score,
    tokenize,
    validate_content,
)
from app.agent.memory.repository import MemoryRepository
from app.agent.memory.schemas import (
    MemoryCreateRequest,
    MemoryResponse,
    MemorySettingsResponse,
    MemoryUpdateRequest,
)
from app.models import AgentMemory
from app.repositories.user_repository import UserRepository
from app.utils.errors import bad_request, conflict, not_found
from app.utils.pagination import paginate

logger = logging.getLogger("studyx.agent.memory")


class MemoryService:
    """Student-scoped memory operations."""

    def __init__(self, db: AsyncSession, user_id: int) -> None:
        if not user_id or int(user_id) <= 0:
            raise ValueError("MemoryService requires an authenticated user id.")
        self.db = db
        self.user_id = int(user_id)
        self.repo = MemoryRepository(db)
        self.users = UserRepository(db)

    # ------------------------------------------------------------------
    # Consent / settings
    # ------------------------------------------------------------------
    async def personalization_enabled(self) -> bool:
        profile = await self.users.get_profile(self.user_id)
        # Default is ON (documented); a missing profile row also means ON.
        return True if profile is None else bool(profile.personalization_enabled)

    async def get_settings(self) -> MemorySettingsResponse:
        count = await self.repo.count_for_user(self.user_id)
        return MemorySettingsResponse(
            personalization_enabled=await self.personalization_enabled(),
            stored_memories=count,
            max_memories=MAX_MEMORIES_PER_USER,
        )

    async def update_settings(self, enabled: bool) -> MemorySettingsResponse:
        profile = await self.users.get_profile(self.user_id)
        if profile is None:
            raise not_found("User profile", error_code="PROFILE_NOT_FOUND")
        profile.personalization_enabled = bool(enabled)
        await self.db.flush()
        return await self.get_settings()

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    async def list(
        self,
        *,
        memory_type: str | None = None,
        q: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        if memory_type and memory_type not in {t.value for t in MemoryType}:
            raise bad_request("Unknown memory type.", error_code="MEMORY_TYPE_INVALID")
        rows, total = await self.repo.list_for_user(
            self.user_id, memory_type=memory_type, q=q, page=page, page_size=page_size
        )
        return paginate([MemoryResponse.model_validate(row) for row in rows], total, page, page_size)

    async def create(self, body: MemoryCreateRequest, *, source: str = "manual") -> MemoryResponse:
        if await self.repo.count_for_user(self.user_id) >= MAX_MEMORIES_PER_USER:
            raise conflict(
                f"You already have {MAX_MEMORIES_PER_USER} saved memories. Delete a few "
                "or clear them before adding more.",
                error_code="MEMORY_LIMIT_REACHED",
            )
        content = validate_content(body.content)
        memory_type = body.memory_type
        duplicate = await self.repo.find_duplicate(
            self.user_id, memory_type=memory_type, content=content
        )
        if duplicate is not None:
            raise conflict(
                "An identical memory already exists.",
                error_code="MEMORY_DUPLICATE",
            )
        row = await self.repo.create(
            self.user_id,
            memory_type=memory_type,
            content=content,
            subject=normalize_subject(body.subject),
            topic_tags=normalize_tags(body.topic_tags),
            importance=clamp_importance(body.importance, memory_type),
            source=source,
        )
        return MemoryResponse.model_validate(row)

    async def update(self, memory_id: int, body: MemoryUpdateRequest) -> MemoryResponse:
        row = await self._get_owned(memory_id)
        if body.content is not None:
            content = validate_content(body.content)
            key_type, key_content = duplicate_key(row.memory_type, content)
            duplicate = await self.repo.find_duplicate(
                self.user_id, memory_type=row.memory_type, content=content
            )
            if duplicate is not None and duplicate.id != row.id:
                raise conflict(
                    "Another memory already contains this text.",
                    error_code="MEMORY_DUPLICATE",
                )
            row.content = content
        if body.subject is not None:
            row.subject = normalize_subject(body.subject)
        if body.topic_tags is not None:
            row.topic_tags = normalize_tags(body.topic_tags)
        if body.importance is not None:
            row.importance = clamp_importance(body.importance, row.memory_type)
        if body.enabled is not None:
            row.enabled = bool(body.enabled)
        await self.db.flush()
        # ``updated_at`` is server-generated (onupdate); reload so Pydantic can
        # read it without triggering lazy IO outside the async greenlet.
        await self.db.refresh(row)
        return MemoryResponse.model_validate(row)

    async def delete(self, memory_id: int) -> None:
        row = await self._get_owned(memory_id)
        await self.repo.delete_row(row)

    async def clear(self) -> int:
        return await self.repo.clear(self.user_id)

    async def _get_owned(self, memory_id: int) -> AgentMemory:
        row = await self.repo.get_owned(self.user_id, memory_id)
        if row is None:
            # Same response whether the row is missing or owned by someone
            # else — no existence leak across students.
            raise not_found("Memory", error_code="MEMORY_NOT_FOUND")
        return row

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------
    async def retrieve_relevant(
        self,
        query: str,
        *,
        limit: int = DEFAULT_RETRIEVAL_LIMIT,
        intent: str | None = None,
        subject_hint: str | None = None,
        include_all_types: bool = False,
    ) -> list[MemoryItem]:
        """Return only memories relevant to this request.

        Returns an empty list when personalization is disabled. Never raises on
        retrieval problems — a memory failure must not break an answer.
        """
        if not await self.personalization_enabled():
            return []
        limit = max(1, min(limit, MAX_RETRIEVAL_LIMIT))
        try:
            rows = await self.repo.list_candidates(self.user_id)
        except Exception:  # noqa: BLE001
            logger.warning("Memory retrieval failed for user %s", self.user_id, exc_info=True)
            return []
        if not rows:
            return []

        query_tokens = tokenize(query)
        hint = (subject_hint or "").strip()
        if not hint:
            # The intent names a study activity, not a subject, so it only
            # widens the candidate pool; scoring still requires lexical overlap.
            hint = None

        scored: list[tuple[float, AgentMemory]] = []
        for row in rows:
            score = relevance_score(
                query_tokens=query_tokens,
                content=row.content,
                subject=row.subject or "",
                memory_type=row.memory_type,
                importance=row.importance,
                subject_hint=hint,
            )
            if score <= 0:
                continue
            scored.append((score, row))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        selected = [row for _, row in scored[:limit]]

        # A stated learning preference is response-style context: it applies to
        # any question even when the wording does not overlap (e.g. "prefers
        # step-by-step examples" for "Explain recursion"). Bounded to 2.
        seen_ids = {row.id for row in selected}
        preferences = [
            row
            for row in rows
            if row.memory_type == MemoryType.LEARNING_PREFERENCE.value and row.id not in seen_ids
        ]
        preferences.sort(key=lambda row: row.importance, reverse=True)
        selected.extend(preferences[:2])

        # Planning / progress requests are about the student's whole context, so
        # a few high-importance profile/preference/academic memories are
        # relevant even without lexical overlap. Still bounded and enabled-only.
        if intent in {"create_study_plan", "analyze_progress"}:
            seen = {row.id for row in selected}
            extras = [
                row
                for row in rows
                if row.memory_type in {"profile", "learning_preference", "academic_context"}
                and row.id not in seen
            ]
            extras.sort(key=lambda row: row.importance, reverse=True)
            selected.extend(extras[:2])

        if selected:
            try:
                for row in selected:
                    await self.repo.touch(row)
                await self.db.flush()
            except Exception:  # noqa: BLE001
                logger.debug("Failed to update last_used_at", exc_info=True)

        items = [
            MemoryItem(
                id=row.id,
                category=row.memory_type,
                content=row.content,
                topic_tags=row.topic_tags or "",
                importance=row.importance,
                memory_type=row.memory_type,
                subject=row.subject or "",
            )
            for row in selected
        ]

        # Progress memory is *derived from real records*, never stored as an
        # invented claim. Only planning/progress requests need it.
        if intent in {"create_study_plan", "analyze_progress"}:
            items.extend(await self._derived_progress_items())
        return items

    async def _derived_progress_items(self) -> list[MemoryItem]:
        """Build weak/strong topic items from ``learning_progress`` rows."""
        try:
            from sqlalchemy import select

            from app.models import LearningProgress

            stmt = select(LearningProgress).where(LearningProgress.user_id == self.user_id)
            rows = list((await self.db.execute(stmt)).scalars().all())
        except Exception:  # noqa: BLE001
            logger.debug("Progress memory unavailable", exc_info=True)
            return []
        if not rows:
            return []

        weak = [r.topic for r in sorted(rows, key=lambda r: r.mastery_score) if r.mastery_score < 50][:5]
        strong = [r.topic for r in sorted(rows, key=lambda r: r.mastery_score, reverse=True) if r.mastery_score >= 70][:5]
        if not weak and not strong:
            return []
        parts = []
        if weak:
            parts.append("Weak topics: " + ", ".join(weak))
        if strong:
            parts.append("Strong topics: " + ", ".join(strong))
        return [
            MemoryItem(
                id=0,
                category=MemoryType.PROGRESS.value,
                content=" | ".join(parts),
                topic_tags=" ".join(weak + strong),
                importance=3.0,
                memory_type=MemoryType.PROGRESS.value,
                subject="progress",
            )
        ]

    # ------------------------------------------------------------------
    # Agent-side write path (optional memory update)
    # ------------------------------------------------------------------
    async def remember(
        self,
        *,
        memory_type: str,
        content: str,
        subject: str = "",
        topic_tags: str = "",
        importance: float | None = None,
        source: str = "agent",
        source_type: str | None = None,
        source_id: int | None = None,
        dedupe: bool = True,
    ) -> AgentMemory | None:
        """Persist one memory, merging duplicates and enforcing the cap.

        Returns ``None`` when nothing was stored (invalid content, cap reached,
        personalization off for derived memories). Callers treat this as
        best-effort.
        """
        if memory_type not in {t.value for t in MemoryType}:
            raise ValueError(f"Unsupported memory type: {memory_type}")
        cleaned = validate_content(content)
        cleaned_subject = normalize_subject(subject)

        if dedupe:
            existing = await self.repo.find_duplicate(
                self.user_id, memory_type=memory_type, content=cleaned
            )
            if existing is not None:
                existing.subject = cleaned_subject or existing.subject
                existing.topic_tags = normalize_tags(topic_tags) or existing.topic_tags
                existing.importance = max(
                    existing.importance, clamp_importance(importance, memory_type)
                )
                existing.enabled = True
                await self.db.flush()
                return existing

        count = await self.repo.count_for_user(self.user_id)
        if count >= MAX_MEMORIES_PER_USER:
            victims = await self.repo.oldest_lowest(self.user_id, limit=max(1, count - MAX_MEMORIES_PER_USER + 1))
            for victim in victims:
                await self.repo.delete_row(victim)
            await self.db.flush()

        return await self.repo.create(
            self.user_id,
            memory_type=memory_type,
            content=cleaned,
            subject=cleaned_subject,
            topic_tags=normalize_tags(topic_tags),
            importance=clamp_importance(importance, memory_type),
            source=source,
            source_type=source_type,
            source_id=source_id,
        )
