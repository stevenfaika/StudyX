"""LLM provider interface and shared result type."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    """Result of a single provider generation."""

    text: str
    provider: str
    model: str | None
    latency_ms: int


class LLMProvider(ABC):
    """Abstract LLM provider.

    Implementations must never leak credentials into return values or logs.
    """

    name: str = "base"

    @abstractmethod
    async def generate(
        self,
        *,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Return a generated completion for `prompt`."""
        raise NotImplementedError
