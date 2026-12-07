"""Data structures for harness runs (no ORM — reports are files)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Category(str, Enum):
    ROUTING = "routing"
    SKILLS = "skills"
    TOOLS = "tools"
    MEMORY = "memory"
    SECURITY = "security"
    OUTPUT = "output"
    REGRESSION = "regression"


ALL_CATEGORIES: tuple[str, ...] = tuple(c.value for c in Category)


class Status(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Assertion:
    name: str
    passed: bool
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScenarioResult:
    scenario_id: str
    name: str
    category: str
    description: str
    expected: str
    actual: str = ""
    status: str = Status.PASSED.value
    assertions: list[Assertion] = field(default_factory=list)
    duration_ms: int = 0
    error: str | None = None
    skip_reason: str | None = None
    tags: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == Status.PASSED.value

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "expected": self.expected,
            "actual": self.actual,
            "status": self.status,
            "assertions": [a.to_dict() for a in self.assertions],
            "duration_ms": self.duration_ms,
            "error": self.error,
            "skip_reason": self.skip_reason,
            "tags": list(self.tags),
        }


@dataclass
class RunSummary:
    run_id: str
    started_at: str
    finished_at: str
    provider_mode: str
    environment: dict[str, Any]
    selection: dict[str, Any]
    results: list[ScenarioResult]
    metrics: dict[str, Any]
    status: str = "completed"
    error: str | None = None

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.status == Status.PASSED.value)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if r.status == Status.FAILED.value)

    @property
    def skipped(self) -> int:
        return sum(1 for r in self.results if r.status == Status.SKIPPED.value)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "provider_mode": self.provider_mode,
            "environment": self.environment,
            "selection": self.selection,
            "status": self.status,
            "error": self.error,
            "summary": {
                "total": len(self.results),
                "passed": self.passed,
                "failed": self.failed,
                "skipped": self.skipped,
            },
            "metrics": self.metrics,
            "results": [r.to_dict() for r in self.results],
        }


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    suffix = datetime.now(timezone.utc).microsecond // 1000
    return f"harness-{stamp}-{suffix:03d}"
