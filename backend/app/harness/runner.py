"""Harness runner — executes scenarios against the real StudyX components.

Design rules:
- one isolated temporary SQLite database per run (student data is never read);
- the real orchestrator, skill registry, tool registry and memory services run;
- skipped scenarios are never reported as passed;
- every scenario has a timeout and an exception becomes an honest failure.
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import platform
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.agent.exceptions import LLMConfigurationError
from app.agent.orchestrator import AgentOrchestrator
from app.agent.prompt_manager import PromptManager
from app.agent.providers import build_provider
from app.agent.providers.mock_provider import MockProvider
from app.agent.skills import build_default_skill_registry
from app.agent.tools import build_default_tool_registry
from app.core.config import get_settings
from app.database.base import Base
from app.harness.configuration import HarnessConfig, get_harness_config
from app.harness.context import HarnessContext
from app.harness.metrics import calculate_metrics, metric_label
from app.harness.models import ALL_CATEGORIES, RunSummary, ScenarioResult, Status, new_run_id, utc_now
from app.harness.report_generator import write_reports
from app.harness.run_store import RunRecord, run_store
from app.harness.scenario_registry import RegisteredScenario, registry

logger = logging.getLogger("studyx.harness.runner")


# ----------------------------------------------------------------------
# Selection
# ----------------------------------------------------------------------
def select_scenarios(
    *,
    suite: str | None = None,
    category: str | None = None,
    scenario: str | None = None,
) -> list[RegisteredScenario]:
    """Resolve CLI/API selection into registered scenarios."""
    import app.harness.scenarios  # noqa: F401 — import registers every scenario

    if scenario:
        found = registry.by_id(scenario)
        if found is None:
            raise ValueError(
                f"Unknown scenario '{scenario}'. Available: {', '.join(sorted(registry.ids()))}"
            )
        return [found]

    if category:
        if category not in ALL_CATEGORIES:
            raise ValueError(
                f"Unknown category '{category}'. Choose one of: {', '.join(ALL_CATEGORIES)}"
            )
        selected = registry.by_category(category)
        if not selected:
            raise ValueError(f"Category '{category}' has no registered scenarios.")
        return selected

    if suite in (None, "all"):
        if suite is None:
            raise ValueError("Provide --suite all, --category <name>, or --scenario <id>.")
        selected = registry.all()
        if not selected:
            raise ValueError("No scenarios are registered.")
        return selected

    raise ValueError(f"Unknown suite '{suite}'. The only suite is 'all'.")


# ----------------------------------------------------------------------
# Context construction
# ----------------------------------------------------------------------
async def build_context(config: HarnessConfig) -> HarnessContext:
    """Create the isolated database + real agent stack for one run."""
    settings = get_settings()
    provider_note = ""
    try:
        provider = build_provider(settings)
    except LLMConfigurationError as exc:  # never silently claim a real provider
        provider = MockProvider(model="mock-model")
        provider_note = f"Configured provider unavailable ({exc}); MockProvider used."

    workdir = Path(tempfile.mkdtemp(prefix="studyx-harness-"))
    database_path = workdir / "harness.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{database_path.as_posix()}",
        echo=False,
        future=True,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    prompt_manager = PromptManager()
    tool_registry = build_default_tool_registry(
        provider=provider, prompt_manager=prompt_manager
    )
    orchestrator = AgentOrchestrator(
        provider=provider,
        skill_registry=build_default_skill_registry(),
        tool_registry=tool_registry,
        prompt_manager=prompt_manager,
    )
    return HarnessContext(
        config=config,
        provider=provider,
        prompt_manager=prompt_manager,
        tool_registry=tool_registry,
        orchestrator=orchestrator,
        session_factory=session_factory,
        engine=engine,
        database_path=database_path,
        provider_note=provider_note,
    )


async def _dispose_context(context: HarnessContext) -> None:
    await context.engine.dispose()
    if not context.config.keep_database:
        shutil.rmtree(context.database_path.parent, ignore_errors=True)


# ----------------------------------------------------------------------
# Execution
# ----------------------------------------------------------------------
async def run_harness(
    *,
    suite: str | None = None,
    category: str | None = None,
    scenario: str | None = None,
    config: HarnessConfig | None = None,
    run_id: str | None = None,
    verbose: bool = True,
) -> RunSummary:
    """Execute the selected scenarios and write reports."""
    config = config or get_harness_config()
    if not config.enabled:
        raise ValueError("The harness is disabled (HARNESS_ENABLED=false).")

    selected = select_scenarios(suite=suite, category=category, scenario=scenario)
    resolved_run_id = run_id or new_run_id()
    context = await build_context(config)
    settings = get_settings()

    environment = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "config_enabled": config.enabled,
        "llm_provider": settings.LLM_PROVIDER,
        "provider_mode": context.provider.name,
        "database": "isolated temporary SQLite",
        "note": context.provider_note or None,
    }
    selection = {
        key: value
        for key, value in {"suite": suite, "category": category, "scenario": scenario}.items()
        if value is not None
    }
    selection["scenario_count"] = len(selected)

    started_at = utc_now()
    results: list[ScenarioResult] = []
    timeout = max(1, config.default_timeout_seconds)

    try:
        for registered in selected:
            assert registered.func is not None
            context.scenario = registered
            started = time.perf_counter()
            try:
                result = await asyncio.wait_for(registered.func(context), timeout=timeout)
                if not isinstance(result, ScenarioResult):
                    raise TypeError(
                        f"Scenario returned {type(result).__name__}, expected ScenarioResult"
                    )
            except asyncio.TimeoutError:
                result = context.result(
                    actual=f"Timed out after {timeout}s",
                    status=Status.FAILED,
                    error=f"Timeout after {timeout}s",
                )
            except Exception as exc:  # noqa: BLE001 — an exception is a failure, not a pass
                logger.exception("Scenario %s raised", registered.id)
                result = context.result(
                    actual="Scenario raised an exception",
                    status=Status.FAILED,
                    error=f"{exc.__class__.__name__}: {exc}",
                )
            result.duration_ms = int((time.perf_counter() - started) * 1000)
            results.append(result)
            if verbose:
                _print_result(result)
    finally:
        await _dispose_context(context)

    metrics = calculate_metrics(results)
    summary = RunSummary(
        run_id=resolved_run_id,
        started_at=started_at,
        finished_at=utc_now(),
        provider_mode=context.provider.name,
        environment=environment,
        selection=selection,
        results=results,
        metrics=metrics,
        status="completed",
    )
    json_file, markdown_file = write_reports(summary, config)
    if verbose:
        _print_summary(summary, json_file, markdown_file)
    return summary


def _print_result(result: ScenarioResult) -> None:
    if result.status == Status.PASSED.value:
        print(f"[PASS] {result.scenario_id} ({result.duration_ms} ms)")
    elif result.status == Status.SKIPPED.value:
        print(f"[SKIP] {result.scenario_id} — {result.skip_reason or 'unavailable'}")
    else:
        detail = result.error or _first_failed_assertion(result) or result.actual
        print(f"[FAIL] {result.scenario_id} ({result.duration_ms} ms) — {detail}")


def _first_failed_assertion(result: ScenarioResult) -> str:
    for assertion in result.assertions:
        if not assertion.passed:
            return f"{assertion.name}: {assertion.detail}"
    return ""


def _print_summary(summary: RunSummary, json_file: Path, markdown_file: Path) -> None:
    metrics = summary.metrics
    print("")
    print("=" * 68)
    print(f"Harness run {summary.run_id}")
    print("=" * 68)
    print(
        f"Total: {metrics['total_scenarios']}  "
        f"Passed: {metrics['passed']}  "
        f"Failed: {metrics['failed']}  "
        f"Skipped: {metrics['skipped']}"
    )
    print(f"Pass rate (passed / executed): {metric_label(metrics['pass_rate'])}")
    average_duration = metrics["average_duration_ms"]
    print(
        f"Average duration: {average_duration} ms"
        if average_duration is not None
        else "Average duration: unavailable"
    )
    for name in (
        "intent_routing_accuracy",
        "skill_execution_success_rate",
        "tool_execution_success_rate",
        "memory_retrieval_success_rate",
        "response_validation_success_rate",
        "security_test_pass_rate",
    ):
        print(f"  {name}: {metric_label(metrics.get(name))}")
    print(f"JSON report:     {json_file}")
    print(f"Markdown report: {markdown_file}")
    print(f"Provider mode:   {summary.provider_mode}")


# ----------------------------------------------------------------------
# API background entry point
# ----------------------------------------------------------------------
async def run_from_api(
    *,
    run_id: str,
    suite: str | None,
    category: str | None,
    scenario: str | None,
    config: HarnessConfig | None = None,
) -> None:
    """Background task used by ``POST /api/v1/harness/run``."""
    config = config or get_harness_config()
    record = run_store.get(run_id)
    if record is not None:
        record.status = "running"
    try:
        summary = await run_harness(
            suite=suite,
            category=category,
            scenario=scenario,
            config=config,
            run_id=run_id,
            verbose=False,
        )
        if record is not None:
            record.status = "completed"
            record.finished_at = summary.finished_at
            record.summary = summary.to_dict()
    except Exception as exc:  # noqa: BLE001 — surface the error to the API consumer
        logger.exception("API harness run %s failed", run_id)
        if record is not None:
            record.status = "failed"
            record.error = f"{exc.__class__.__name__}: {exc}"
            record.finished_at = utc_now()


# ----------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------
def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.harness.runner",
        description="Run the StudyX AI agent evaluation harness.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--suite", choices=["all"], help="Run every registered scenario.")
    group.add_argument("--category", choices=list(ALL_CATEGORIES), help="Run one category.")
    group.add_argument("--scenario", help="Run one scenario by id.")
    parser.add_argument(
        "--quiet", action="store_true", help="Only print the final summary."
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        summary = asyncio.run(
            run_harness(
                suite=args.suite,
                category=args.category,
                scenario=args.scenario,
                verbose=not args.quiet,
            )
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0 if summary.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
