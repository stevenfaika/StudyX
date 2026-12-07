"""Pydantic schemas for the AI agent chat endpoint."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AgentChatRequest(BaseModel):
    """A student message sent to the agent."""

    message: str = Field(..., min_length=1, max_length=5000, description="The student's request")
    conversation_id: str | None = Field(
        default=None,
        max_length=64,
        description="Optional id to group a conversation (not persisted yet)",
    )
    options: dict[str, Any] | None = Field(
        default=None,
        description=(
            "Optional structured parameters for the selected skill, for example "
            '{"count": 5, "difficulty": "hard"}, {"answers": {"0": "B"}}, '
            '{"subjects": ["Biology"], "deadline": "2026-12-20", "daily_hours": 2}, '
            'or {"action": "list"}.'
        ),
    )


class AgentChatResponse(BaseModel):
    """Structured response returned by the orchestrator."""

    success: bool
    request_id: str
    intent: str
    selected_skill: str | None = None
    provider: str
    response: str
    tools_used: list[str] = Field(default_factory=list)
    execution_time_ms: int
    status: str
    warnings: list[str] = Field(default_factory=list)
    # Step 9: transparency without leaking content — how many stored memories
    # shaped this answer, and whether personalization is switched on.
    memories_used: int = Field(
        default=0,
        description="Number of relevant saved memories injected into this request (not their contents)",
    )
    personalization_enabled: bool = Field(
        default=True,
        description="Whether the student has personalization switched on",
    )
