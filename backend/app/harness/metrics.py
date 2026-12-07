"""Metric calculation with correct denominators.

Rules:
- skipped scenarios are never counted as passed;
- every rate divides by (passed + failed) for that category, never by total;
- a rate with a zero denominator is ``None`` and reported as "unavailable"
  rather than invented.
"""
from __future__ import annotations

from typing import Any, Iterable

from app.harness.models import Category, ScenarioResult, Status

_CATEGORY_METRIC = {
    Category.ROUTING.value: "intent_routing_accuracy",
    Category.SKILLS.value: "skill_execution_success_rate",
    Category.TOOLS.value: "tool_execution_success_rate",
    Category.MEMORY.value: "memory_retrieval_success_rate",
    Category.OUTPUT.value: "response_validation_success_rate",
    Category.SECURITY.value: "security_test_pass_rate",
}


def _rate(passed: int, failed: int) -> float | None:
    executed = passed + failed
    if executed == 0:
        return None
    return round(passed / executed * 100, 2)


def calculate_metrics(results: Iterable[ScenarioResult]) -> dict[str, Any]:
    rows = list(results)
    passed = sum(1 for r in rows if r.status == Status.PASSED.value)
    failed = sum(1 for r in rows if r.status == Status.FAILED.value)
    skipped = sum(1 for r in rows if r.status == Status.SKIPPED.value)
    executed = passed + failed

    durations = [r.duration_ms for r in rows if r.status != Status.SKIPPED.value]
    average_duration = round(sum(durations) / len(durations), 1) if durations else None

    metrics: dict[str, Any] = {
        "total_scenarios": len(rows),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "executed": executed,
        "pass_rate": _rate(passed, failed),
        "average_duration_ms": average_duration,
        "categories": {},
    }

    for category in (c.value for c in Category):
        cat_rows = [r for r in rows if r.category == category]
        cat_passed = sum(1 for r in cat_rows if r.status == Status.PASSED.value)
        cat_failed = sum(1 for r in cat_rows if r.status == Status.FAILED.value)
        cat_skipped = sum(1 for r in cat_rows if r.status == Status.SKIPPED.value)
        metrics["categories"][category] = {
            "total": len(cat_rows),
            "passed": cat_passed,
            "failed": cat_failed,
            "skipped": cat_skipped,
            "pass_rate": _rate(cat_passed, cat_failed),
        }
        metric_name = _CATEGORY_METRIC.get(category)
        if metric_name:
            metrics[metric_name] = _rate(cat_passed, cat_failed)

    for metric_name in _CATEGORY_METRIC.values():
        metrics.setdefault(metric_name, None)

    return metrics


def metric_label(value: float | None) -> str:
    return "unavailable" if value is None else f"{value:.2f}%"
