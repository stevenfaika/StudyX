"""WebSearchTool — configurable external search, never fabricated results."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app.agent.exceptions import AgentError, AgentValidationError
from app.agent.tool_registry import BaseTool
from app.core.config import Settings, get_settings


@dataclass
class SearchResult:
    title: str
    snippet: str
    url: str


class SearchProvider(ABC):
    name = "unavailable"
    available = False
    reason = "No search provider is configured."

    @abstractmethod
    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        raise NotImplementedError


class UnavailableSearchProvider(SearchProvider):
    def __init__(self, reason: str | None = None) -> None:
        self.reason = reason or (
            "Web search is not configured. Set WEB_SEARCH_PROVIDER and "
            "WEB_SEARCH_API_KEY to enable it."
        )

    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        return []


class TavilySearchProvider(SearchProvider):
    name = "tavily"
    available = True

    def __init__(self, api_key: str, *, timeout: float = 15.0) -> None:
        if not api_key:
            raise AgentValidationError("A search API key is required.")
        self._api_key = api_key
        self._timeout = timeout

    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        payload = {
            "api_key": self._api_key,
            "query": query,
            "max_results": max_results,
            "search_depth": "basic",
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post("https://api.tavily.com/search", json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise AgentError("The web search provider timed out.") from exc
        except httpx.HTTPError as exc:
            raise AgentError("The web search provider request failed.") from exc
        except ValueError as exc:
            raise AgentError("The web search provider returned an invalid response.") from exc

        results: list[SearchResult] = []
        for item in (data.get("results") or [])[:max_results]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            snippet = str(item.get("content") or item.get("snippet") or "").strip()
            url = str(item.get("url") or "").strip()
            if title and url:
                results.append(SearchResult(title=title, snippet=snippet, url=url))
        return results


def build_search_provider(settings: Settings | None = None) -> SearchProvider:
    settings = settings or get_settings()
    provider = (settings.WEB_SEARCH_PROVIDER or "none").strip().lower()
    if provider in ("none", "", "disabled"):
        return UnavailableSearchProvider()
    if provider == "tavily":
        if not settings.WEB_SEARCH_API_KEY:
            return UnavailableSearchProvider(
                "WEB_SEARCH_PROVIDER=tavily but WEB_SEARCH_API_KEY is empty."
            )
        return TavilySearchProvider(
            settings.WEB_SEARCH_API_KEY, timeout=settings.WEB_SEARCH_TIMEOUT_SECONDS
        )
    return UnavailableSearchProvider(f"Unknown web search provider '{provider}'.")


class WebSearchInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    query: str = Field(min_length=1, max_length=300)
    max_results: int = Field(default=5, ge=1, le=10)


class WebSearchTool(BaseTool):
    name = "web_search"
    description = (
        "Searches the web through a configured provider and returns titles, "
        "snippets, and source URLs. Reports unavailability instead of inventing."
    )
    input_schema = WebSearchInput
    timeout_seconds = 20.0

    def __init__(self, provider: SearchProvider | None = None) -> None:
        self.provider = provider or build_search_provider()

    async def run(self, payload: WebSearchInput) -> dict:
        query = payload.query.strip()
        if not query:
            raise AgentValidationError("Search query must not be empty.")

        if not self.provider.available:
            return {
                "available": False,
                "provider": self.provider.name,
                "query": query,
                "results": [],
                "message": self.provider.reason,
            }

        results = await self.provider.search(query, payload.max_results)
        return {
            "available": True,
            "provider": self.provider.name,
            "query": query,
            "results": [asdict(item) for item in results],
            "count": len(results),
            "message": "No results were returned by the provider." if not results else "",
        }
