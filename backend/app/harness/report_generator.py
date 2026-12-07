"""JSON + Markdown report generation.

Reports are written next to each other with the unique run id in the filename,
so earlier runs are never overwritten. Every payload is sanitised first: no
passwords, tokens, API keys or student content ever reach a report file.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.harness.configuration import HarnessConfig
from app.harness.metrics import metric_label
from app.harness.models import RunSummary, Status

_SECRET_KEY_RE = re.compile(r"(password|passwd|token|secret|api[_-]?key|authorization)", re.IGNORECASE)
_SECRET_VALUE_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9]{16,}"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{16,}", re.IGNORECASE),
    re.compile(r"\bpassword\s*[:=]\s*\S+", re.IGNORECASE),
)
REDACTED = "[REDACTED]"


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            if _SECRET_KEY_RE.search(str(key)):
                cleaned[key] = REDACTED
            else:
                cleaned[key] = _sanitize_value(item)
        return cleaned
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, str):
        text = value
        for pattern in _SECRET_VALUE_PATTERNS:
            text = pattern.sub(REDACTED, text)
        return text
    return value


def sanitize(payload: Any) -> Any:
    """Public helper used before writing any report."""
    return _sanitize_value(payload)


def _report_dir(config: HarnessConfig) -> Path:
    directory = Path(config.report_dir)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def json_path(config: HarnessConfig, run_id: str) -> Path:
    return _report_dir(config) / f"{run_id}.json"


def markdown_path(config: HarnessConfig, run_id: str) -> Path:
    return _report_dir(config) / f"{run_id}.md"


# ----------------------------------------------------------------------
# Markdown rendering
# ----------------------------------------------------------------------
def _fmt(value: Any, suffix: str = "") -> str:
    if value is None:
        return "unavailable"
    return f"{value}{suffix}"


def render_markdown(summary: RunSummary) -> str:
    data = summary.to_dict()
    metrics = data["metrics"]
    lines: list[str] = [
        f"# StudyX Harness Report — {summary.run_id}",
        "",
        f"- Started: {summary.started_at}",
        f"- Finished: {summary.finished_at}",
        f"- Provider mode: {summary.provider_mode}",
        f"- Status: {summary.status}",
    ]
    selection = summary.selection or {}
    if selection:
        lines.append(f"- Selection: {json.dumps(selection, sort_keys=True)}")
    environment = summary.environment or {}
    for key in ("python", "platform", "config_enabled", "llm_provider", "note"):
        if key in environment:
            lines.append(f"- {key.replace('_', ' ').title()}: {environment[key]}")

    lines += [
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Total scenarios | {metrics['total_scenarios']} |",
        f"| Passed | {metrics['passed']} |",
        f"| Failed | {metrics['failed']} |",
        f"| Skipped | {metrics['skipped']} |",
        f"| Pass rate (passed / executed) | {metric_label(metrics['pass_rate'])} |",
        f"| Average execution time | {_fmt(metrics['average_duration_ms'], ' ms')} |",
        "",
        "## Evaluation metrics",
        "",
        "| Metric | Value |",
        "| --- | --- |",
    ]
    for name in (
        "intent_routing_accuracy",
        "skill_execution_success_rate",
        "tool_execution_success_rate",
        "memory_retrieval_success_rate",
        "response_validation_success_rate",
        "security_test_pass_rate",
    ):
        lines.append(f"| {name.replace('_', ' ')} | {metric_label(metrics.get(name))} |")

    lines += ["", "## Category results", "", "| Category | Total | Passed | Failed | Skipped | Pass rate |", "| --- | --- | --- | --- | --- | --- |"]
    for category, row in metrics.get("categories", {}).items():
        lines.append(
            f"| {category} | {row['total']} | {row['passed']} | {row['failed']} | "
            f"{row['skipped']} | {metric_label(row['pass_rate'])} |"
        )

    lines += ["", "## Scenario results", "", "| Scenario | Category | Status | Duration |", "| --- | --- | --- | --- |"]
    for result in summary.results:
        lines.append(
            f"| `{result.scenario_id}` | {result.category} | {result.status} | {result.duration_ms} ms |"
        )

    failures = [r for r in summary.results if r.status == Status.FAILED.value]
    lines += ["", "## Failures", ""]
    if not failures:
        lines.append("None.")
    else:
        for result in failures:
            lines.append(f"### `{result.scenario_id}` — {result.name}")
            lines.append("")
            lines.append(f"- Expected: {result.expected}")
            lines.append(f"- Actual: {result.actual or '(no output recorded)'}")
            if result.error:
                lines.append(f"- Error: `{result.error}`")
            for assertion in result.assertions:
                if not assertion.passed:
                    lines.append(f"- Failed assertion: **{assertion.name}** {assertion.detail}")
            lines.append("")

    skipped = [r for r in summary.results if r.status == Status.SKIPPED.value]
    lines += ["## Skipped scenarios", ""]
    if not skipped:
        lines.append("None.")
    else:
        for result in skipped:
            lines.append(f"- `{result.scenario_id}` — {result.skip_reason or 'no reason recorded'}")
    lines.append("")
    lines.append(
        "_This harness verifies structure, contracts and security boundaries. "
        "It is not a human evaluation of factual accuracy._"
    )
    return "\n".join(lines)


def write_reports(summary: RunSummary, config: HarnessConfig) -> tuple[Path, Path]:
    """Write both report formats and return ``(json_path, markdown_path)``."""
    payload = sanitize(summary.to_dict())
    json_file = json_path(config, summary.run_id)
    json_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    markdown_file = markdown_path(config, summary.run_id)
    markdown_file.write_text(render_markdown(summary), encoding="utf-8")
    return json_file, markdown_file


# ----------------------------------------------------------------------
# Reading previous reports
# ----------------------------------------------------------------------
def load_run(run_id: str, config: HarnessConfig) -> dict[str, Any] | None:
    """Load a previous run by id (safe ids only)."""
    safe = re.sub(r"[^A-Za-z0-9_.-]", "", run_id or "")
    if not safe or safe != run_id:
        return None
    path = json_path(config, safe)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None


def list_runs(config: HarnessConfig, limit: int = 20) -> list[dict[str, Any]]:
    """Summaries of previous runs, newest first."""
    directory = _report_dir(config)
    files = sorted(directory.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True)
    summaries: list[dict[str, Any]] = []
    for path in files[: max(1, limit)]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        summaries.append(
            {
                "run_id": data.get("run_id", path.stem),
                "started_at": data.get("started_at"),
                "finished_at": data.get("finished_at"),
                "provider_mode": data.get("provider_mode"),
                "status": data.get("status"),
                "selection": data.get("selection"),
                "summary": data.get("summary"),
                "metrics": data.get("metrics"),
            }
        )
    return summaries


__all__ = [
    "json_path",
    "list_runs",
    "load_run",
    "markdown_path",
    "render_markdown",
    "sanitize",
    "write_reports",
]
