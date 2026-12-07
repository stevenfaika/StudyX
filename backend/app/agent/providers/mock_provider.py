"""Deterministic mock LLM provider.

Used for automated tests and offline demos. It performs **no network calls**
and its output is explicitly labelled so nobody mistakes it for a real LLM.
"""
from __future__ import annotations

import hashlib

from app.agent.providers.base import LLMProvider, LLMResponse


class MockProvider(LLMProvider):
    """Hash-based deterministic provider.

    The same (system, prompt) input always yields the same output, which makes
    SDK-free tests reproducible.
    """

    name = "mock"

    def __init__(
        self,
        *,
        model: str = "mock-model",
        canned_responses: dict[str, str] | None = None,
    ) -> None:
        self.model = model
        self._canned = canned_responses or {}

    async def generate(
        self,
        *,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        digest = hashlib.sha256(f"{system or ''}\n{prompt}".encode("utf-8")).hexdigest()

        # Exact-match canned response takes priority (useful for tests).
        if prompt in self._canned:
            text = self._canned[prompt]
        else:
            preview = " ".join(prompt.split())[:140]
            text = (
                "[MOCK PROVIDER] No real LLM call was made. "
                f"Deterministic stub response (fingerprint {digest[:10]}). "
                f"Prompt preview: {preview!r}"
            )

        return LLMResponse(
            text=text,
            provider=self.name,
            model=self.model,
            latency_ms=0,
        )
