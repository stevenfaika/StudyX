"""Structural validation for skill outputs."""
from __future__ import annotations

from app.agent.exceptions import AgentResponseValidationError
from app.agent.state import SkillResult


class ResponseValidator:
    """Validates that a SkillResult is safe to return to the student."""

    def __init__(self, *, max_response_length: int = 20_000) -> None:
        self.max_response_length = max_response_length

    def validate(
        self,
        result: SkillResult | None,
        *,
        intent: str,
        skill_name: str,
    ) -> SkillResult:
        if result is None:
            raise AgentResponseValidationError(
                f"Skill '{skill_name}' returned no result."
            )
        if not isinstance(result, SkillResult):
            raise AgentResponseValidationError(
                f"Skill '{skill_name}' returned an unexpected type "
                f"{type(result).__name__} instead of SkillResult."
            )
        if not isinstance(result.text, str):
            raise AgentResponseValidationError(
                f"Skill '{skill_name}' returned a non-string response body."
            )
        text = result.text.strip()
        if not text:
            raise AgentResponseValidationError(
                f"Skill '{skill_name}' returned an empty response for intent '{intent}'."
            )
        if len(text) > self.max_response_length:
            raise AgentResponseValidationError(
                f"Skill '{skill_name}' response exceeds {self.max_response_length} characters."
            )
        if result.requires_sources and not result.source_refs:
            raise AgentResponseValidationError(
                f"Intent '{intent}' requires cited sources but skill '{skill_name}' "
                "returned none."
            )

        # Normalise whitespace on the returned object.
        result.text = text
        return result
