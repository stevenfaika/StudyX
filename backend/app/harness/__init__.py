"""Harness Engineering — automated evaluation of the StudyX AI agent.

The harness executes *real* application components (orchestrator, skills,
tools, memory, auth) against an isolated temporary SQLite database. It never
reads or writes student data and never fabricates results: a scenario only
passes when the real code behaves as expected.

Public entry points:
    python -m app.harness.runner --suite all
    python -m app.harness.runner --category security
    python -m app.harness.runner --scenario calculator_safe_expression
"""
from __future__ import annotations

from app.harness.configuration import HarnessConfig, get_harness_config
from app.harness.models import (
    ALL_CATEGORIES,
    Assertion,
    Category,
    RunSummary,
    ScenarioResult,
    Status,
)

__all__ = [
    "ALL_CATEGORIES",
    "Assertion",
    "Category",
    "HarnessConfig",
    "RunSummary",
    "ScenarioResult",
    "Status",
    "get_harness_config",
]
