"""Skill registry and BaseSkill interface.

A *skill* is a higher-level capability that owns an intent and may call tools
and the LLM. Only a minimal `general_question` skill ships in this step so the
orchestrator can be verified end-to-end; the six study skills arrive later.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.agent.exceptions import (
    AgentValidationError,
    DuplicateRegistrationError,
    SkillNotFoundError,
)
from app.agent.state import SkillResult

if TYPE_CHECKING:  # avoid runtime import cycle
    from app.agent.context import SkillContext


@dataclass(frozen=True)
class SkillInfo:
    name: str
    description: str
    supported_intents: tuple[str, ...] = field(default_factory=tuple)


class BaseSkill(ABC):
    """Standard skill interface."""

    name: str = "base_skill"
    description: str = ""
    supported_intents: tuple[str, ...] = ()

    def validate_input(self, message: str) -> None:
        """Validate the raw student message. Raise AgentValidationError if bad."""
        if not isinstance(message, str) or not message.strip():
            raise AgentValidationError(f"Skill '{self.name}' received an empty message.")

    @abstractmethod
    async def execute(self, context: "SkillContext") -> SkillResult:
        """Run the skill and return a SkillResult."""
        raise NotImplementedError


class SkillRegistry:
    """In-memory registry of skills with safe lookup semantics."""

    def __init__(self) -> None:
        self._skills: "OrderedDict[str, BaseSkill]" = OrderedDict()

    # ---------- Registration ----------
    def register(self, skill: BaseSkill) -> None:
        if not getattr(skill, "name", None):
            raise AgentValidationError("Skill must define a non-empty 'name'.")
        if skill.name in self._skills:
            raise DuplicateRegistrationError(f"Skill '{skill.name}' is already registered.")
        if not skill.supported_intents:
            raise AgentValidationError(
                f"Skill '{skill.name}' must declare at least one supported intent."
            )
        self._skills[skill.name] = skill

    # ---------- Lookup ----------
    def find_by_name(self, name: str) -> BaseSkill | None:
        return self._skills.get(name)

    def require(self, name: str) -> BaseSkill:
        skill = self.find_by_name(name)
        if skill is None:
            raise SkillNotFoundError(f"Skill '{name}' is not registered.")
        return skill

    def find_by_intent(self, intent: str) -> BaseSkill | None:
        for skill in self._skills.values():
            if intent in skill.supported_intents:
                return skill
        return None

    def list_skills(self) -> list[SkillInfo]:
        return [
            SkillInfo(
                name=s.name,
                description=s.description,
                supported_intents=tuple(s.supported_intents),
            )
            for s in self._skills.values()
        ]

    def __contains__(self, name: str) -> bool:
        return name in self._skills

    def __len__(self) -> int:
        return len(self._skills)
