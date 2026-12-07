"""AgentOrchestrator — the single entry point for AI-assisted student requests."""
from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.context import MemoryManager, SkillContext
from app.agent.exceptions import (
    AgentError,
    AgentResponseValidationError,
    AgentValidationError,
    LLMProviderError,
)
from app.agent.intent_classifier import BaseIntentClassifier, Intents, RuleBasedIntentClassifier
from app.agent.prompt_manager import PromptManager
from app.agent.providers.base import LLMProvider
from app.agent.response_validator import ResponseValidator
from app.agent.skill_registry import SkillRegistry
from app.agent.state import AgentResult, AgentState
from app.agent.tool_registry import ToolRegistry
from app.core.config import get_settings
from app.repositories.resource_repositories import AgentLogRepository

logger = logging.getLogger("studyx.agent.orchestrator")

MemoryFactory = Callable[[AsyncSession, int], MemoryManager]


class AgentOrchestrator:
    """Coordinates validation → intent → skill → memory → execute → validate → log."""

    def __init__(
        self,
        *,
        provider: LLMProvider,
        skill_registry: SkillRegistry,
        tool_registry: ToolRegistry,
        prompt_manager: PromptManager | None = None,
        validator: ResponseValidator | None = None,
        classifier: BaseIntentClassifier | None = None,
        memory_factory: MemoryFactory | None = None,
        max_message_length: int | None = None,
    ) -> None:
        self.provider = provider
        self.skills = skill_registry
        self.tools = tool_registry
        self.prompts = prompt_manager or PromptManager()
        self.validator = validator or ResponseValidator()
        self.classifier = classifier or RuleBasedIntentClassifier()
        self._memory_factory: MemoryFactory = memory_factory or MemoryManager
        self.max_message_length = (
            max_message_length
            if max_message_length is not None
            else get_settings().AGENT_MAX_MESSAGE_LENGTH
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    async def handle(
        self,
        *,
        db: AsyncSession,
        user_id: int,
        message: str,
        conversation_id: str | None = None,
        options: dict | None = None,
    ) -> AgentResult:
        """Run the full pipeline for one student message."""
        started = time.perf_counter()
        request_id = uuid.uuid4().hex

        # 1. Request validation / normalisation
        normalized = self._normalize_message(message)

        state = AgentState(
            request_id=request_id,
            user_id=user_id,
            message=normalized,
            conversation_id=conversation_id,
        )
        memory = self._memory_factory(db, user_id)

        # 2. Intent classification (rule-based, not an LLM)
        intent_result = self.classifier.classify(normalized)
        state.intent = intent_result.intent
        state.intent_confidence = intent_result.confidence
        state.matched_keywords = intent_result.matched_keywords

        # 3. Retrieve only memories relevant to this request (user-scoped).
        #    A memory failure must never block an answer.
        try:
            memory_items = await memory.recall(
                normalized, limit=5, intent=intent_result.intent
            )
            state.personalization_enabled = await memory.personalization_enabled()
        except Exception:  # noqa: BLE001
            logger.warning("Memory recall failed for user %s", user_id, exc_info=True)
            memory_items = []
        state.memories_used = len(memory_items)

        # 4. Skill selection
        skill = self.skills.find_by_intent(intent_result.intent)
        if skill is None:
            available = ", ".join(s.name for s in self.skills.list_skills()) or "(none)"
            text = (
                f"I recognised this as a '{intent_result.intent}' request, but that "
                f"capability is not available yet. Available skills: {available}."
            )
            duration = self._elapsed_ms(started)
            await self._log(
                db,
                state=state,
                status="unsupported",
                duration_ms=duration,
                error_message=None,
                response_text=text,
            )
            return self._result(
                state,
                success=False,
                text=text,
                duration_ms=duration,
                status="unsupported_intent",
            )

        state.skill_name = skill.name
        skill.validate_input(normalized)

        context = SkillContext(
            user_id=user_id,
            message=normalized,
            intent=intent_result.intent,
            request_id=request_id,
            memory=memory_items,
            tools=self.tools,
            prompts=self.prompts,
            llm=self.provider,
            conversation_id=conversation_id,
            options=dict(options or {}),
            db=db,
        )

        # 5 & 6. Skill execution (skills invoke tools as needed)
        try:
            result = await skill.execute(context)
        except LLMProviderError as exc:
            duration = self._elapsed_ms(started)
            await self._log(
                db,
                state=state,
                status="error",
                duration_ms=duration,
                error_message=str(exc),
                response_text=None,
            )
            raise
        except AgentError as exc:
            duration = self._elapsed_ms(started)
            await self._log(
                db,
                state=state,
                status="error",
                duration_ms=duration,
                error_message=str(exc),
                response_text=None,
            )
            text = f"The '{skill.name}' skill could not complete your request: {exc}"
            return self._result(
                state, success=False, text=text, duration_ms=duration, status="error"
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected skill failure in %s", skill.name)
            duration = self._elapsed_ms(started)
            await self._log(
                db,
                state=state,
                status="error",
                duration_ms=duration,
                error_message=f"{exc.__class__.__name__}: {exc}",
                response_text=None,
            )
            return self._result(
                state,
                success=False,
                text="Something went wrong while generating the response. Please try again.",
                duration_ms=duration,
                status="error",
            )

        state.tools_used = list(result.tools_used or [])
        state.warnings.extend(result.warnings or [])

        # 7. Response validation
        try:
            result = self.validator.validate(
                result, intent=state.intent, skill_name=skill.name
            )
        except AgentResponseValidationError as exc:
            duration = self._elapsed_ms(started)
            await self._log(
                db,
                state=state,
                status="error",
                duration_ms=duration,
                error_message=str(exc),
                response_text=None,
            )
            return self._result(
                state,
                success=False,
                text="The generated response did not pass validation and was discarded.",
                duration_ms=duration,
                status="invalid_response",
            )

        # Optional memory update: deliberately omitted.
        # Step 9 policy is explicit — StudyX does not store every conversation
        # turn. Students add profile/preference/context memories themselves and
        # progress memories are derived from real records at retrieval time.

        duration = self._elapsed_ms(started)

        # 9. Execution logging
        await self._log(
            db,
            state=state,
            status="success",
            duration_ms=duration,
            error_message=None,
            response_text=result.text,
            metadata=result.metadata,
            tools_used=result.tools_used,
        )

        return self._result(
            state,
            success=True,
            text=result.text,
            duration_ms=duration,
            status="completed",
            tools_used=result.tools_used,
            warnings=result.warnings,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _normalize_message(self, message: str) -> str:
        if not isinstance(message, str):
            raise AgentValidationError("Message must be a string.")
        normalized = message.strip()
        if not normalized:
            raise AgentValidationError("Message must not be empty.")
        if len(normalized) > self.max_message_length:
            raise AgentValidationError(
                f"Message exceeds the {self.max_message_length} character limit."
            )
        return normalized

    @staticmethod
    def _elapsed_ms(started: float) -> int:
        return int((time.perf_counter() - started) * 1000)

    def _result(
        self,
        state: AgentState,
        *,
        success: bool,
        text: str,
        duration_ms: int,
        status: str,
        tools_used: list[str] | None = None,
        warnings: list[str] | None = None,
    ) -> AgentResult:
        return AgentResult(
            success=success,
            request_id=state.request_id,
            intent=state.intent,
            selected_skill=state.skill_name,
            provider=self.provider.name,
            response=text,
            tools_used=list(tools_used or state.tools_used),
            execution_time_ms=duration_ms,
            status=status,
            warnings=list(warnings if warnings is not None else state.warnings),
            memories_used=state.memories_used,
            personalization_enabled=state.personalization_enabled,
        )

    async def _log(
        self,
        db: AsyncSession,
        *,
        state: AgentState,
        status: str,
        duration_ms: int,
        error_message: str | None,
        response_text: str | None,
        metadata: dict | None = None,
        tools_used: list[str] | None = None,
    ) -> None:
        try:
            metadata = metadata or {}
            final_payload = {
                "intent": state.intent,
                "skill": state.skill_name,
                "status": status,
                "response_preview": (response_text or "")[:500],
                "tools_used": tools_used or state.tools_used,
            }
            await AgentLogRepository(db).record(
                user_id=state.user_id,
                intent=state.intent or "unknown",
                skill_name=state.skill_name,
                status=status,
                duration_ms=duration_ms,
                error_message=error_message,
                prompt_sent=metadata.get("prompt_sent"),
                raw_llm_output=metadata.get("raw_llm_output"),
                final_response_json=json.dumps(final_payload, default=str),
                llm_provider=self.provider.name,
                llm_model=metadata.get("llm_model"),
                prompt_version=metadata.get("prompt_version"),
            )
        except Exception:  # noqa: BLE001 — logging must never break the request
            logger.exception("Failed to persist agent execution log")


__all__ = ["AgentOrchestrator", "Intents"]
