"""Memory domain types.

The ORM model is the existing ``agent_memories`` table (see
``app/models/tables.py``). This module defines the type taxonomy and the
read-only value object handed to skills, so the memory subsystem has no second
source of truth.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.models import AgentMemory

__all__ = ["AgentMemory", "MemoryItem", "MemoryType", "TYPE_DESCRIPTIONS"]


class MemoryType(str, Enum):
    """Supported memory categories (stored in ``agent_memories.memory_type``)."""

    PROFILE = "profile"
    LEARNING_PREFERENCE = "learning_preference"
    ACADEMIC_CONTEXT = "academic_context"
    INTERACTION = "interaction"
    PROGRESS = "progress"


TYPE_DESCRIPTIONS: dict[str, str] = {
    MemoryType.PROFILE.value: "Information you provided about yourself",
    MemoryType.LEARNING_PREFERENCE.value: "How you like explanations and study material",
    MemoryType.ACADEMIC_CONTEXT.value: "Subjects, topics and goals you are working on",
    MemoryType.INTERACTION.value: "Useful notes from earlier StudyX interactions",
    MemoryType.PROGRESS.value: "Derived from your real quiz and study records",
}


@dataclass(frozen=True)
class MemoryItem:
    """A memory as seen by a skill / prompt.

    ``category`` is kept for prompt rendering compatibility; for new rows it
    mirrors ``memory_type``.
    """

    id: int
    category: str
    content: str
    topic_tags: str
    importance: float
    memory_type: str = MemoryType.INTERACTION.value
    subject: str = ""
