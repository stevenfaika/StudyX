"""Orchestrator-facing memory manager.

Thin, backwards-compatible facade over :class:`MemoryService`. The orchestrator
(and older tests) call ``recall(query, limit=…)`` and
``remember(category=…, content=…)``; this module keeps those signatures while
adding personalization consent, relevance ranking, deduplication and caps.

Retrieval is *fail-open for the answer, fail-closed for privacy*: a memory
error returns no memories but never breaks the student's response, and a
disabled personalization setting always yields no memories.
"""
from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.memory.models import AgentMemory, MemoryItem, MemoryType
from app.agent.memory.policies import DEFAULT_RETRIEVAL_LIMIT
from app.agent.memory.service import MemoryService

logger = logging.getLogger("studyx.agent.memory")

# Legacy category names written by earlier steps map onto the new taxonomy.
_LEGACY_MAP: dict[str, str] = {
    "agent_turn": MemoryType.INTERACTION.value,
    "tutor_turn": MemoryType.INTERACTION.value,
    "homework_turn": MemoryType.INTERACTION.value,
    "insight": MemoryType.ACADEMIC_CONTEXT.value,
}

_GREETINGS = {
    "hi", "hello", "hey", "thanks", "thank you", "ok", "okay", "yes", "no",
    "good morning", "good night", "bye", "goodbye",
}


def should_remember_interaction(message: str, answer: str) -> bool:
    """Only keep substantive exchanges, never every chat message."""
    text = (message or "").strip()
    if len(text) < 12 or text.casefold() in _GREETINGS:
        return False
    if text.casefold().startswith(("create a study plan", "generate flashcards")):
        return False
    return bool(answer and answer.strip())


class MemoryManager:
    """Student-scoped memory facade used by the agent pipeline."""

    def __init__(self, db: AsyncSession, user_id: int) -> None:
        if user_id is None or int(user_id) <= 0:
            raise ValueError("MemoryManager requires a positive user_id.")
        self.db = db
        self.user_id = int(user_id)
        self.service = MemoryService(db, int(user_id))

    async def recall(
        self,
        query: str,
        *,
        limit: int = DEFAULT_RETRIEVAL_LIMIT,
        intent: str | None = None,
        subject: str | None = None,
    ) -> list[MemoryItem]:
        """Relevant memories for this request, or ``[]`` when disabled."""
        return await self.service.retrieve_relevant(
            query, limit=limit, intent=intent, subject_hint=subject
        )

    async def remember(
        self,
        *,
        category: str,
        content: str,
        topic_tags: str | list[str] = "",
        source_type: str | None = None,
        source_id: int | None = None,
        importance: float = 1.0,
        memory_type: str | None = None,
        subject: str = "",
    ) -> AgentMemory | None:
        """Best-effort write. Invalid or duplicate content never raises."""
        resolved = memory_type or _LEGACY_MAP.get(category) or MemoryType.INTERACTION.value
        tags = " ".join(topic_tags) if isinstance(topic_tags, list) else topic_tags
        try:
            return await self.service.remember(
                memory_type=resolved,
                content=content,
                subject=subject,
                topic_tags=tags,
                importance=importance,
                source="agent",
                source_type=source_type,
                source_id=source_id,
            )
        except Exception as exc:  # noqa: BLE001 — memory writes never break a request
            logger.warning(
                "Memory write rejected for user %s: %s", self.user_id, exc, exc_info=False
            )
            return None

    async def personalization_enabled(self) -> bool:
        return await self.service.personalization_enabled()


__all__ = ["MemoryManager", "MemoryItem", "AgentMemory", "should_remember_interaction"]
