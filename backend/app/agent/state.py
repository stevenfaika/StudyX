"""Pipeline state containers shared by the orchestrator and skills."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AgentState:
    """Mutable state for a single orchestrator request."""

    request_id: str
    user_id: int
    message: str
    conversation_id: str | None = None

    intent: str = ""
    intent_confidence: float = 0.0
    matched_keywords: list[str] = field(default_factory=list)
    skill_name: str | None = None

    status: str = "pending"  # pending | completed | unsupported | error
    tools_used: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    memories_used: int = 0
    personalization_enabled: bool = True


@dataclass
class SkillResult:
    """What a skill returns after execution.

    `text` is the user-facing answer. `metadata` is used for telemetry only
    (prompt sent, raw provider output, model name) and must never contain
    credentials.
    """

    text: str
    tools_used: list[str] = field(default_factory=list)
    source_refs: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    requires_sources: bool = False
    warnings: list[str] = field(default_factory=list)


@dataclass
class AgentResult:
    """Final structured result returned to the API layer."""

    success: bool
    request_id: str
    intent: str
    selected_skill: str | None
    provider: str
    response: str
    tools_used: list[str]
    execution_time_ms: int
    status: str
    warnings: list[str] = field(default_factory=list)
    # Step 9 — count only; memory contents are never exposed to the client.
    memories_used: int = 0
    personalization_enabled: bool = True
