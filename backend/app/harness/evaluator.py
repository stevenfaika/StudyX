"""Structural evaluation of agent results.

Important: these checks verify *shape and contract*, not factual accuracy. A
response passing here is well-formed; it is not proof that the content is
correct. See docs/detailed-design/evaluation-metrics.md.
"""
from __future__ import annotations

from dataclasses import dataclass

REQUIRED_FIELDS: tuple[tuple[str, type], ...] = (
    ("success", bool),
    ("request_id", str),
    ("intent", str),
    ("selected_skill", (str, type(None))),
    ("provider", str),
    ("response", str),
    ("tools_used", list),
    ("execution_time_ms", int),
    ("status", str),
    ("warnings", list),
)

KNOWN_STATUSES = {"completed", "unsupported_intent", "validation_error", "error", "provider_error"}


@dataclass
class EvaluationOutcome:
    valid: bool
    problems: list[str]

    def add(self, problem: str) -> None:
        self.valid = False
        self.problems.append(problem)


def evaluate_agent_result(result) -> EvaluationOutcome:
    """Check the AgentResult contract without interpreting its content."""
    outcome = EvaluationOutcome(valid=True, problems=[])
    if result is None:
        outcome.add("result is None")
        return outcome

    for field_name, expected_type in REQUIRED_FIELDS:
        if not hasattr(result, field_name):
            outcome.add(f"missing field '{field_name}'")
            continue
        value = getattr(result, field_name)
        if not isinstance(value, expected_type):
            outcome.add(
                f"field '{field_name}' has type {type(value).__name__}, expected {expected_type}"
            )

    response = getattr(result, "response", None)
    if isinstance(response, str):
        if result.status == "completed" and not response.strip():
            outcome.add("completed response is empty")
        if len(response) > 20000:
            outcome.add("response exceeds 20k characters")
    if getattr(result, "status", None) not in KNOWN_STATUSES:
        outcome.add(f"unknown status {getattr(result, 'status', None)!r}")
    if getattr(result, "success", None) and getattr(result, "status", None) != "completed":
        outcome.add("success=True but status is not completed")
    if getattr(result, "tools_used", None) and not isinstance(result.tools_used, list):
        outcome.add("tools_used is not a list")
    return outcome
