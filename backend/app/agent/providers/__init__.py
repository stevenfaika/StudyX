"""Provider factory — chooses an implementation from settings."""
from __future__ import annotations

from app.agent.exceptions import LLMConfigurationError
from app.agent.providers.base import LLMProvider, LLMResponse
from app.agent.providers.mock_provider import MockProvider
from app.agent.providers.openai_provider import OpenAICompatibleProvider
from app.core.config import Settings, get_settings

_OPENAI_ALIASES = {"openai", "openai_compatible", "openai-compatible", "openai_compatible_provider"}


def build_provider(settings: Settings | None = None) -> LLMProvider:
    """Build the configured provider.

    Raises LLMConfigurationError for unknown provider names or missing
    credentials. Callers that want a soft failure handle this explicitly.
    """
    settings = settings or get_settings()
    name = (settings.LLM_PROVIDER or "mock").strip().lower()

    if name == "mock":
        return MockProvider(model="mock-model")

    if name in _OPENAI_ALIASES:
        return OpenAICompatibleProvider(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_API_BASE,
            model=settings.LLM_MODEL,
            timeout_seconds=float(settings.LLM_TIMEOUT_SECONDS),
        )

    raise LLMConfigurationError(f"Unknown LLM_PROVIDER '{settings.LLM_PROVIDER}'")


def build_provider_safe(settings: Settings | None = None) -> LLMProvider:
    """Like build_provider but falls back to MockProvider on misconfiguration.

    A warning is emitted so the fallback is visible in logs (never silently).
    """
    import logging

    logger = logging.getLogger("studyx.agent.llm")
    try:
        return build_provider(settings)
    except LLMConfigurationError as exc:
        logger.warning("LLM provider unavailable (%s); falling back to MockProvider.", exc)
        return MockProvider(model="mock-model")


__all__ = [
    "LLMProvider",
    "LLMResponse",
    "MockProvider",
    "OpenAICompatibleProvider",
    "build_provider",
    "build_provider_safe",
]
