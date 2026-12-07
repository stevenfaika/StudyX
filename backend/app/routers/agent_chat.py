"""Versioned AI agent chat endpoint.

This router is separate from `app/routers/resources.py` so the new v1 agent
surface can evolve without touching the Step 3 endpoints.
"""
from __future__ import annotations

from functools import lru_cache

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent import AgentOrchestrator, build_default_orchestrator
from app.agent.exceptions import (
    AgentValidationError,
    LLMConfigurationError,
    LLMProviderError,
)
from app.database.connection import get_db
from app.models import User
from app.routers.deps import get_current_user
from app.schemas.agent import AgentChatRequest, AgentChatResponse
from app.utils.errors import AppError

router = APIRouter(prefix="/api/v1/agent", tags=["agent-v1"])


@lru_cache
def get_orchestrator() -> AgentOrchestrator:
    """Process-wide orchestrator (provider + registries built once)."""
    return build_default_orchestrator()


@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(
    body: AgentChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> AgentChatResponse:
    """Send a message to the StudyX agent.

    Requires a valid Bearer token. The orchestrator only ever sees the
    authenticated user's id, so its memory/log access is student-scoped.
    """
    try:
        result = await orchestrator.handle(
            db=db,
            user_id=current_user.id,
            message=body.message,
            conversation_id=body.conversation_id,
            options=body.options,
        )
    except AgentValidationError as exc:
        raise AppError(422, str(exc), error_code="AGENT_VALIDATION_ERROR") from exc
    except LLMConfigurationError as exc:
        raise AppError(
            503,
            "The AI service is not configured. Please contact the administrator.",
            error_code="AGENT_LLM_UNCONFIGURED",
        ) from exc
    except LLMProviderError as exc:
        raise AppError(
            502,
            "The AI service is temporarily unavailable. Please try again shortly.",
            error_code="AGENT_LLM_UNAVAILABLE",
        ) from exc

    return AgentChatResponse(
        success=result.success,
        request_id=result.request_id,
        intent=result.intent,
        selected_skill=result.selected_skill,
        provider=result.provider,
        response=result.response,
        tools_used=result.tools_used,
        execution_time_ms=result.execution_time_ms,
        status=result.status,
        warnings=result.warnings,
        memories_used=result.memories_used,
        personalization_enabled=result.personalization_enabled,
    )


@router.get("/skills")
async def list_agent_skills(
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
):
    """List skills registered in the orchestrator (metadata only)."""
    return [
        {
            "name": info.name,
            "description": info.description,
            "supported_intents": list(info.supported_intents),
        }
        for info in orchestrator.skills.list_skills()
    ]
