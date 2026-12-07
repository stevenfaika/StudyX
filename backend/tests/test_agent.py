"""Tests for the Step 4 AI agent layer.

Covers intent classification, registries, tools, providers, prompt building,
response validation, orchestrator execution, API integration, memory isolation,
and execution logging. No paid API key is required — MockProvider is used.
"""
from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.agent.context import MemoryItem, MemoryManager
from app.agent.exceptions import (
    AgentResponseValidationError,
    AgentValidationError,
    DuplicateRegistrationError,
    LLMProviderError,
    PromptBuildError,
    SkillNotFoundError,
    ToolExecutionError,
    ToolNotFoundError,
)
from app.agent.intent_classifier import Intents, RuleBasedIntentClassifier
from app.agent.orchestrator import AgentOrchestrator
from app.agent.prompt_manager import PromptManager
from app.agent.providers.base import LLMProvider, LLMResponse
from app.agent.providers.mock_provider import MockProvider
from app.agent.response_validator import ResponseValidator
from app.agent.skill_registry import BaseSkill, SkillRegistry
from app.agent.skills import build_default_skill_registry
from app.agent.skills.general import GeneralQuestionSkill
from app.agent.state import SkillResult
from app.agent.tool_registry import BaseTool, ToolRegistry
from app.core.security import hash_password
from app.models import AgentExecutionLog, AgentMemory
from app.repositories.user_repository import UserRepository


# ---------------------------------------------------------------------------
# Test doubles
# ---------------------------------------------------------------------------
class EchoTool(BaseTool):
    name = "echo"
    description = "Returns the supplied text"

    async def run(self, payload: dict):
        return {"echo": payload.get("text", "")}


class BoomTool(BaseTool):
    name = "boom"
    description = "Always fails"

    async def run(self, payload: dict):
        raise RuntimeError("kaboom")


class EchoToolSkill(BaseSkill):
    name = "echo_skill"
    description = "Calls the echo tool"
    supported_intents = (Intents.GENERAL_QUESTION,)

    async def execute(self, context) -> SkillResult:
        result = await context.tools.execute("echo", {"text": context.message})
        return SkillResult(
            text=f"echo: {result['echo']}",
            tools_used=["echo"],
        )


class FailingProvider(LLMProvider):
    name = "failing"

    async def generate(self, *, prompt, system=None, temperature=0.2, max_tokens=None):
        raise LLMProviderError("simulated network failure")


async def _create_user(db, email: str | None = None):
    return await UserRepository(db).create(
        email=email or f"agent_{uuid.uuid4().hex[:8]}@example.com",
        hashed_password=hash_password("pw123456"),
        display_name="Agent Tester",
    )


def _orchestrator(provider: LLMProvider | None = None, registry: SkillRegistry | None = None,
                  tools: ToolRegistry | None = None) -> AgentOrchestrator:
    return AgentOrchestrator(
        provider=provider or MockProvider(),
        skill_registry=registry or build_default_skill_registry(),
        tool_registry=tools or ToolRegistry(),
    )


# ---------------------------------------------------------------------------
# 1. Intent classification (rule-based, deterministic)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "message,expected",
    [
        ("help me solve this derivative problem", Intents.HOMEWORK_HELP),
        ("summarize chapter 4 into study notes", Intents.GENERATE_NOTES),
        ("make flashcards for cell biology", Intents.GENERATE_FLASHCARDS),
        ("quiz me on chapter 2", Intents.TEST_PREPARATION),
        ("create a study plan for my finals", Intents.CREATE_STUDY_PLAN),
        ("how am i doing in biology", Intents.ANALYZE_PROGRESS),
        ("according to the document, what is the thesis?", Intents.DOCUMENT_QUESTION),
        ("explain gradient descent simply", Intents.TUTOR_QUESTION),
        ("what is the capital of France?", Intents.GENERAL_QUESTION),
    ],
)
def test_intent_classification(message: str, expected: str):
    result = RuleBasedIntentClassifier().classify(message)
    assert result.intent == expected
    assert result.classifier == "rule_based"


def test_intent_classification_empty_message_falls_back():
    result = RuleBasedIntentClassifier().classify("   ")
    assert result.intent == Intents.GENERAL_QUESTION
    assert result.confidence == 0.0


# ---------------------------------------------------------------------------
# 2 & 3. Skill registry
# ---------------------------------------------------------------------------
def test_skill_registration_and_lookup():
    registry = SkillRegistry()
    registry.register(GeneralQuestionSkill())

    assert registry.find_by_name("general_question") is not None
    assert registry.find_by_intent(Intents.TUTOR_QUESTION) is not None
    assert registry.find_by_intent("does_not_exist") is None
    assert len(registry.list_skills()) == 1


def test_duplicate_skill_registration_prevented():
    registry = SkillRegistry()
    registry.register(GeneralQuestionSkill())
    with pytest.raises(DuplicateRegistrationError):
        registry.register(GeneralQuestionSkill())


def test_unknown_skill_handled_safely():
    registry = SkillRegistry()
    assert registry.find_by_name("missing") is None
    with pytest.raises(SkillNotFoundError):
        registry.require("missing")


# ---------------------------------------------------------------------------
# 4. Tool registry
# ---------------------------------------------------------------------------
def test_tool_registration_and_listing():
    tools = ToolRegistry()
    tools.register(EchoTool())
    assert tools.find("echo") is not None
    assert [t.name for t in tools.list_tools()] == ["echo"]
    with pytest.raises(DuplicateRegistrationError):
        tools.register(EchoTool())


@pytest.mark.asyncio
async def test_tool_execution_success():
    tools = ToolRegistry()
    tools.register(EchoTool())
    result = await tools.execute("echo", {"text": "hello"})
    assert result == {"echo": "hello"}


@pytest.mark.asyncio
async def test_tool_missing_and_failure_handling():
    tools = ToolRegistry()
    with pytest.raises(ToolNotFoundError):
        await tools.execute("nope", {})

    tools.register(BoomTool())
    with pytest.raises(ToolExecutionError):
        await tools.execute("boom", {})


@pytest.mark.asyncio
async def test_tool_input_validation_rejects_non_dict():
    tools = ToolRegistry()
    tools.register(EchoTool())
    with pytest.raises(AgentValidationError):
        await tools.execute("echo", ["not", "a", "dict"])


# ---------------------------------------------------------------------------
# 6. LLM providers
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_mock_provider_is_deterministic():
    provider = MockProvider()
    first = await provider.generate(prompt="same prompt", system="same system")
    second = await provider.generate(prompt="same prompt", system="same system")
    assert first.text == second.text
    assert first.provider == "mock"
    assert "MOCK PROVIDER" in first.text
    assert "No real LLM call was made" in first.text


@pytest.mark.asyncio
async def test_mock_provider_canned_response():
    provider = MockProvider(canned_responses={"hi": "canned answer"})
    result = await provider.generate(prompt="hi")
    assert result.text == "canned answer"


# ---------------------------------------------------------------------------
# 7. Prompt manager
# ---------------------------------------------------------------------------
def test_prompt_manager_builds_fenced_prompt():
    manager = PromptManager()
    bundle = manager.build_prompt(
        intent=Intents.HOMEWORK_HELP,
        user_message="Help me integrate x^2",
        context_items=[
            MemoryItem(id=1, category="agent_turn", content="I struggle with integrals",
                       topic_tags="homework_help", importance=1.0)
        ],
    )
    assert "StudyX" in bundle.system
    assert "step by step" in bundle.system
    assert "<<<USER_MESSAGE" in bundle.user
    assert "Help me integrate x^2" in bundle.user
    assert "REFERENCE CONTEXT" in bundle.user
    assert "I struggle with integrals" in bundle.user
    # Untrusted context must never be promoted into the system prompt.
    assert "I struggle with integrals" not in bundle.system


def test_prompt_manager_rejects_empty_message():
    with pytest.raises(PromptBuildError):
        PromptManager().build_prompt(intent=Intents.GENERAL_QUESTION, user_message="  ")


# ---------------------------------------------------------------------------
# 8. Response validation
# ---------------------------------------------------------------------------
def test_response_validator_accepts_valid_result():
    validator = ResponseValidator()
    result = validator.validate(
        SkillResult(text="  ok  "), intent=Intents.GENERAL_QUESTION, skill_name="general_question"
    )
    assert result.text == "ok"


def test_response_validator_rejects_bad_results():
    validator = ResponseValidator()
    with pytest.raises(AgentResponseValidationError):
        validator.validate(None, intent="general_question", skill_name="s")
    with pytest.raises(AgentResponseValidationError):
        validator.validate(SkillResult(text="   "), intent="general_question", skill_name="s")
    with pytest.raises(AgentResponseValidationError):
        validator.validate("not a result", intent="general_question", skill_name="s")


def test_response_validator_requires_sources_when_flagged():
    validator = ResponseValidator()
    with pytest.raises(AgentResponseValidationError):
        validator.validate(
            SkillResult(text="answer", requires_sources=True),
            intent=Intents.DOCUMENT_QUESTION,
            skill_name="doc_skill",
        )
    ok = validator.validate(
        SkillResult(text="answer", requires_sources=True, source_refs=["doc:1"]),
        intent=Intents.DOCUMENT_QUESTION,
        skill_name="doc_skill",
    )
    assert ok.source_refs == ["doc:1"]


# ---------------------------------------------------------------------------
# 9. Complete orchestrator execution
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_orchestrator_complete_execution(db_session):
    user = await _create_user(db_session)
    orchestrator = _orchestrator()

    result = await orchestrator.handle(
        db=db_session, user_id=user.id, message="explain what recursion means"
    )

    assert result.success is True
    assert result.status == "completed"
    assert result.intent == Intents.TUTOR_QUESTION
    assert result.selected_skill == "general_question"
    assert result.provider == "mock"
    assert result.response
    assert result.tools_used == []
    assert result.execution_time_ms >= 0
    assert len(result.request_id) == 32


@pytest.mark.asyncio
async def test_orchestrator_records_tools_used(db_session):
    user = await _create_user(db_session)
    registry = SkillRegistry()
    registry.register(EchoToolSkill())
    tools = ToolRegistry()
    tools.register(EchoTool())
    orchestrator = _orchestrator(registry=registry, tools=tools)

    result = await orchestrator.handle(db=db_session, user_id=user.id, message="ping")

    assert result.success is True
    assert result.tools_used == ["echo"]
    assert result.response == "echo: ping"


@pytest.mark.asyncio
async def test_unknown_intent_returns_unsupported(db_session):
    user = await _create_user(db_session)
    registry = SkillRegistry()
    registry.register(GeneralQuestionSkill())
    orchestrator = _orchestrator(registry=registry)

    result = await orchestrator.handle(
        db=db_session, user_id=user.id, message="make flashcards for chapter 3"
    )

    assert result.success is False
    assert result.status == "unsupported_intent"
    assert result.intent == Intents.GENERATE_FLASHCARDS
    assert result.selected_skill is None


@pytest.mark.asyncio
async def test_provider_error_is_logged_and_raised(db_session):
    user = await _create_user(db_session)
    orchestrator = _orchestrator(provider=FailingProvider())

    with pytest.raises(LLMProviderError):
        await orchestrator.handle(db=db_session, user_id=user.id, message="hello there")

    logs = (await db_session.execute(
        select(AgentExecutionLog).where(AgentExecutionLog.user_id == user.id)
    )).scalars().all()
    assert len(logs) == 1
    assert logs[0].status == "error"
    assert "simulated network failure" in (logs[0].error_message or "")


@pytest.mark.asyncio
async def test_empty_message_rejected_by_orchestrator(db_session):
    user = await _create_user(db_session)
    orchestrator = _orchestrator()
    with pytest.raises(AgentValidationError):
        await orchestrator.handle(db=db_session, user_id=user.id, message="   ")


# ---------------------------------------------------------------------------
# 10. Execution logging
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_execution_log_content(db_session):
    user = await _create_user(db_session)
    orchestrator = _orchestrator()

    await orchestrator.handle(db=db_session, user_id=user.id, message="explain photosynthesis")

    logs = (await db_session.execute(
        select(AgentExecutionLog).where(AgentExecutionLog.user_id == user.id)
    )).scalars().all()
    assert len(logs) == 1
    log = logs[0]
    assert log.intent == Intents.TUTOR_QUESTION
    assert log.skill_name == "general_question"
    assert log.status == "success"
    assert log.llm_provider == "mock"
    assert log.duration_ms >= 0
    assert log.prompt_sent and "USER_MESSAGE" in log.prompt_sent
    assert log.raw_llm_output and "MOCK PROVIDER" in log.raw_llm_output


# ---------------------------------------------------------------------------
# 11. Memory isolation between students
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_memory_is_isolated_per_user(db_session):
    user_a = await _create_user(db_session)
    user_b = await _create_user(db_session)

    # Step 9: turns are no longer auto-saved, so seed one explicit memory each.
    await MemoryManager(db_session, user_a.id).remember(
        category="interaction", content="potato cultivation notes for agriculture", topic_tags="potato"
    )
    await MemoryManager(db_session, user_b.id).remember(
        category="interaction", content="quantum physics notes", topic_tags="physics"
    )

    memory_a = MemoryManager(db_session, user_a.id)
    memory_b = MemoryManager(db_session, user_b.id)

    hits_a = await memory_a.recall("potato")
    hits_b = await memory_b.recall("potato")

    assert len(hits_a) >= 1
    assert all("potato" in hit.content.lower() for hit in hits_a)
    assert hits_b == []

    # Direct DB check: every stored memory belongs to its own user.
    all_rows = (await db_session.execute(select(AgentMemory))).scalars().all()
    assert {row.user_id for row in all_rows} == {user_a.id, user_b.id}


# ---------------------------------------------------------------------------
# 12. API integration
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_agent_chat_endpoint_requires_auth(client: AsyncClient):
    resp = await client.post("/api/v1/agent/chat", json={"message": "hello"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_agent_chat_endpoint_success(client: AsyncClient, auth_headers):
    resp = await client.post(
        "/api/v1/agent/chat",
        headers=auth_headers,
        json={"message": "explain recursion"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["provider"] == "mock"
    assert body["intent"] == Intents.TUTOR_QUESTION
    assert body["selected_skill"] == "general_question"
    assert body["response"]
    assert isinstance(body["tools_used"], list)
    assert isinstance(body["execution_time_ms"], int)
    assert body["status"] == "completed"
    assert "request_id" in body


@pytest.mark.asyncio
async def test_agent_chat_endpoint_validates_empty_message(client: AsyncClient, auth_headers):
    resp = await client.post(
        "/api/v1/agent/chat", headers=auth_headers, json={"message": ""}
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_agent_skills_endpoint(client: AsyncClient):
    resp = await client.get("/api/v1/agent/skills")
    assert resp.status_code == 200
    names = [s["name"] for s in resp.json()]
    assert "general_question" in names
