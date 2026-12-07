"""StudyX AI agent package.

Public entry point: `build_default_orchestrator()` wires the provider, skill
registry, tool registry, prompt manager, and validator together.
"""
from __future__ import annotations

from app.agent.intent_classifier import Intents, RuleBasedIntentClassifier
from app.agent.orchestrator import AgentOrchestrator
from app.agent.prompt_manager import PromptManager
from app.agent.providers import build_provider_safe
from app.agent.response_validator import ResponseValidator
from app.agent.skills import build_default_skill_registry
from app.agent.tool_registry import ToolRegistry
from app.agent.tools import build_default_tool_registry

__all__ = [
    "AgentOrchestrator",
    "Intents",
    "RuleBasedIntentClassifier",
    "PromptManager",
    "ResponseValidator",
    "ToolRegistry",
    "build_default_orchestrator",
]


def build_default_orchestrator() -> AgentOrchestrator:
    """Construct the default orchestrator used by the API.

    Missing LLM configuration degrades safely to MockProvider (with a warning)
    instead of crashing the whole API — see Step 2's reliability decision.
    """
    provider = build_provider_safe()
    prompt_manager = PromptManager()
    return AgentOrchestrator(
        provider=provider,
        skill_registry=build_default_skill_registry(),
        tool_registry=build_default_tool_registry(
            provider=provider, prompt_manager=prompt_manager
        ),
        prompt_manager=prompt_manager,
        validator=ResponseValidator(),
        classifier=RuleBasedIntentClassifier(),
    )
