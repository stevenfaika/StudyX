"""Typed exceptions raised by the StudyX agent layer.

Every exception here is independent of FastAPI — the API layer maps them to
HTTP responses. This keeps the agent reusable outside the web request cycle.
"""
from __future__ import annotations


class AgentError(Exception):
    """Base class for all agent-layer errors."""


class AgentValidationError(AgentError):
    """The incoming student request is invalid (empty, too long, bad shape)."""


class SkillNotFoundError(AgentError):
    """Requested skill is not registered."""


class SkillUnavailableError(AgentError):
    """A skill cannot run with the supplied inputs or configured provider.

    Raised instead of fabricating academic content (for example when only the
    deterministic MockProvider is configured and no source material was given).
    """


class DuplicateRegistrationError(AgentError):
    """Attempted to register a skill or tool twice with the same name."""


class ToolNotFoundError(AgentError):
    """Requested tool is not registered."""


class ToolExecutionError(AgentError):
    """A tool raised while executing."""


class PromptBuildError(AgentError):
    """The prompt manager could not build a prompt for the given intent."""


class AgentResponseValidationError(AgentError):
    """A skill produced a response that fails structural validation."""


class LLMProviderError(AgentError):
    """The configured LLM provider failed (network, timeout, malformed reply)."""


class LLMConfigurationError(AgentError):
    """The LLM provider is mis-configured (missing key, unknown provider)."""
