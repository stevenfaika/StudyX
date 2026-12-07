"""Shared helpers used by the six StudyX study skills.

Pure text helpers live in ``app.agent.text_utils`` so tools can reuse them
without importing the skills package. This module keeps the skill-facing API
(prompt call, DB requirement, fallback warnings) and re-exports the text tools.
"""
from __future__ import annotations

from app.agent.context import SkillContext
from app.agent.exceptions import AgentError
from app.agent.prompt_manager import PromptBundle
from app.agent.providers.base import LLMResponse
from app.agent.text_utils import (
    MOCK_BANNER,
    detect_count,
    detect_difficulty,
    keywords,
    one_line,
    parse_json_payload,
    sentences,
    strip_command_prefix,
)

__all__ = [
    "MOCK_BANNER",
    "call_llm",
    "call_tool",
    "detect_count",
    "detect_difficulty",
    "fallback_warnings",
    "keywords",
    "memory_source_refs",
    "one_line",
    "parse_json_payload",
    "require_db",
    "sentences",
    "strip_command_prefix",
    "used_tools",
]


def require_db(context: SkillContext):
    """Return the skill context's DB session or fail clearly."""
    if context.db is None:
        raise AgentError(
            "This skill requires a database session, but none was supplied."
        )
    return context.db


async def call_llm(
    context: SkillContext,
    *,
    extra_instructions: str | None = None,
    temperature: float = 0.2,
    extra_context=None,
) -> tuple[PromptBundle, LLMResponse]:
    """Build the intent prompt with PromptManager and call the provider."""
    context_items = list(context.memory)
    if extra_context:
        context_items.extend(extra_context)
    bundle = context.prompts.build_prompt(
        intent=context.intent,
        user_message=context.message,
        context_items=context_items,
        extra_instructions=extra_instructions,
    )
    response = await context.llm.generate(
        prompt=bundle.user,
        system=bundle.system,
        temperature=temperature,
    )
    return bundle, response


def fallback_warnings(context: SkillContext) -> list[str]:
    """Warn (explicitly) whenever MockProvider produced the content."""
    if context.llm.name == "mock":
        return [
            "Deterministic fallback: MockProvider made no real LLM call, so this "
            "content is not AI-authored."
        ]
    return []


def memory_source_refs(context: SkillContext) -> list[str]:
    return [f"memory:{item.id}" for item in context.memory]


async def call_tool(context: SkillContext, name: str, payload: dict, fallback_tool=None):
    """Run a registered tool, or an equivalent local instance in unit tests.

    Registered tools go through ToolRegistry (schema validation, timeout,
    logging). A fallback instance keeps skills usable with an empty registry.
    """
    if name in context.tools:
        return await context.tools.execute(name, payload)
    if fallback_tool is None:
        raise AgentError(f"Tool '{name}' is not available.")
    normalized = await fallback_tool.validate_input(payload)
    return await fallback_tool.run(normalized)


def used_tools(context: SkillContext, *names: str) -> list[str]:
    """Only report tools that were actually registered and invoked."""
    return [name for name in names if name in context.tools]
