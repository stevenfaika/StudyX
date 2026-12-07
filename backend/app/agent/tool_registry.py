"""Tool registry and BaseTool interface.

Tools are thin, validated capabilities (PDF parsing, calculator, DB access).
Each tool declares an optional Pydantic input schema; the registry validates
the payload, enforces a timeout, logs the outcome, and wraps failures.
"""
from __future__ import annotations

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from app.agent.exceptions import (
    AgentValidationError,
    DuplicateRegistrationError,
    SkillUnavailableError,
    ToolExecutionError,
    ToolNotFoundError,
)

logger = logging.getLogger("studyx.agent.tools")


@dataclass(frozen=True)
class ToolInfo:
    name: str
    description: str


class BaseTool(ABC):
    """Base interface every tool implements."""

    name: str = "base_tool"
    description: str = ""
    input_schema: type[BaseModel] | None = None
    timeout_seconds: float = 10.0

    async def validate_input(self, payload: dict[str, Any]):
        """Validate + normalize the payload. Raise AgentValidationError if bad."""
        if payload is None:
            payload = {}
        if not isinstance(payload, dict):
            raise AgentValidationError(
                f"Tool '{self.name}' expects a dict payload, got {type(payload).__name__}."
            )
        if self.input_schema is None:
            return payload
        try:
            return self.input_schema(**payload)
        except ValidationError as exc:
            details = "; ".join(
                f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
                for error in exc.errors()[:4]
            )
            raise AgentValidationError(
                f"Invalid input for tool '{self.name}': {details}"
            ) from exc

    @abstractmethod
    async def run(self, payload: Any) -> Any:
        """Execute the tool and return its result."""
        raise NotImplementedError


class ToolRegistry:
    """In-memory registry of available tools."""

    def __init__(self) -> None:
        self._tools: "OrderedDict[str, BaseTool]" = OrderedDict()

    # ---------- Registration ----------
    def register(self, tool: BaseTool) -> None:
        if not getattr(tool, "name", None):
            raise AgentValidationError("Tool must define a non-empty 'name'.")
        if tool.name in self._tools:
            raise DuplicateRegistrationError(f"Tool '{tool.name}' is already registered.")
        self._tools[tool.name] = tool

    # ---------- Lookup ----------
    def find(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def get(self, name: str) -> BaseTool:
        tool = self.find(name)
        if tool is None:
            raise ToolNotFoundError(f"Tool '{name}' is not registered.")
        return tool

    def list_tools(self) -> list[ToolInfo]:
        return [ToolInfo(name=t.name, description=t.description) for t in self._tools.values()]

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)

    # ---------- Execution ----------
    async def execute(self, name: str, payload: dict[str, Any] | None = None) -> Any:
        tool = self.get(name)
        normalized = await tool.validate_input(payload or {})
        started = time.perf_counter()
        try:
            result = await asyncio.wait_for(
                tool.run(normalized), timeout=tool.timeout_seconds
            )
        except asyncio.TimeoutError as exc:
            logger.warning("tool=%s status=timeout", name)
            raise ToolExecutionError(
                f"Tool '{name}' timed out after {tool.timeout_seconds}s."
            ) from exc
        except AgentValidationError:
            logger.warning("tool=%s status=invalid_input", name)
            raise
        except ToolExecutionError:
            logger.warning("tool=%s status=failed", name)
            raise
        except SkillUnavailableError:
            # Deliberate "cannot run with these inputs" message. It is written
            # for the student and must reach them intact instead of a class name.
            logger.warning("tool=%s status=unavailable", name)
            raise
        except Exception as exc:  # noqa: BLE001 — convert any tool failure
            logger.warning("tool=%s status=error error=%s", name, exc.__class__.__name__)
            raise ToolExecutionError(
                f"Tool '{name}' failed: {exc.__class__.__name__}"
            ) from exc
        logger.info(
            "tool=%s status=success duration_ms=%d",
            name,
            int((time.perf_counter() - started) * 1000),
        )
        return result
