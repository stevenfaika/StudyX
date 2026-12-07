"""Execution context for the agent layer.

Memory types live in :mod:`app.agent.memory`; this module re-exports the facade
so existing imports keep working (`from app.agent.context import MemoryManager`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.agent.memory.manager import MemoryManager, should_remember_interaction
from app.agent.memory.models import MemoryItem

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.agent.prompt_manager import PromptManager
    from app.agent.providers.base import LLMProvider
    from app.agent.tool_registry import ToolRegistry

__all__ = [
    "MemoryItem",
    "MemoryManager",
    "SkillContext",
    "should_remember_interaction",
]


@dataclass
class SkillContext:
    """Everything a skill needs to execute, without importing the orchestrator."""

    user_id: int
    message: str
    intent: str
    request_id: str
    memory: list[MemoryItem]
    tools: "ToolRegistry"
    prompts: "PromptManager"
    llm: "LLMProvider"
    conversation_id: str | None = None
    options: dict = field(default_factory=dict)
    # Student-scoped DB session. Skills that persist or read records use it;
    # the orchestrator always supplies it. Optional so the context stays easy
    # to construct in unit tests.
    db: "AsyncSession | None" = None
