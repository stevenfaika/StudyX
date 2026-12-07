"""OpenAI-compatible chat completion provider.

Works with OpenAI or any endpoint exposing the `/chat/completions` shape.
Credentials come exclusively from application settings (environment); they are
never logged, echoed, or stored in the database.
"""
from __future__ import annotations

import logging
import time

import httpx

from app.agent.exceptions import LLMConfigurationError, LLMProviderError
from app.agent.providers.base import LLMProvider, LLMResponse

logger = logging.getLogger("studyx.agent.llm")


class OpenAICompatibleProvider(LLMProvider):
    name = "openai_compatible"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float = 30.0,
    ) -> None:
        if not api_key:
            raise LLMConfigurationError(
                "LLM_API_KEY is not configured; cannot use the OpenAI-compatible provider."
            )
        if not base_url:
            raise LLMConfigurationError(
                "LLM_API_BASE is not configured; cannot use the OpenAI-compatible provider."
            )
        # Store privately; never expose via __repr__/logs.
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self.model = model
        self._timeout = timeout_seconds

    async def generate(
        self,
        *,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        url = f"{self._base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise LLMProviderError(f"LLM request timed out after {self._timeout}s") from exc
        except httpx.HTTPError as exc:
            # Deliberately not including request headers/URL query in the message.
            raise LLMProviderError(f"LLM network error: {exc.__class__.__name__}") from exc

        latency_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code >= 400:
            # Do not echo response bodies that could contain credentials.
            raise LLMProviderError(
                f"LLM endpoint returned HTTP {response.status_code}"
            )

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError("LLM endpoint returned an unexpected payload shape") from exc

        if not isinstance(content, str) or not content.strip():
            raise LLMProviderError("LLM endpoint returned an empty completion")

        return LLMResponse(
            text=content.strip(),
            provider=self.name,
            model=self.model,
            latency_ms=latency_ms,
        )
