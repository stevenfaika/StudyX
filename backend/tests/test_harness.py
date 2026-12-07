"""Step 10 — harness engineering tests.

These tests exercise the harness itself: registration, dataset loading, real
scenario execution, assertions, metrics, report generation, CLI behaviour and
the authenticated API surface. They do not call a paid LLM.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from httpx import AsyncClient

from app.harness.assertions import Checks
from app.harness.configuration import HarnessConfig
from app.harness.dataset_loader import DatasetError, load_dataset
from app.harness.metrics import calculate_metrics
from app.harness.models import RunSummary, ScenarioResult, Status
from app.harness.report_generator import load_run, sanitize, write_reports
from app.harness.run_store import RunStore
from app.harness.runner import main as runner_main
from app.harness.runner import run_harness
from app.harness.scenario_registry import (
    DuplicateScenarioError,
    RegisteredScenario,
    ScenarioRegistry,
    registry,
)


# ---------------------------------------------------------------------------
# Registration / dataset
# ---------------------------------------------------------------------------
def test_scenarios_are_registered():
    import app.harness.scenarios  # noqa: F401

    items = registry.all()
    ids = registry.ids()
    assert len(items) >= 30
    assert len(ids) == len(set(ids))
    assert {item.category for item in items} == {
        "routing",
        "skills",
        "tools",
        "memory",
        "security",
        "output",
        "regression",
    }


def test_registry_rejects_duplicates():
    local = ScenarioRegistry()
    item = RegisteredScenario(
        id="duplicate_demo",
        name="Duplicate",
        category="routing",
        description="demo",
        expected="fail",
    )
    local.register(item)
    with pytest.raises(DuplicateScenarioError):
        local.register(item)


def test_dataset_loading():
    rows = load_dataset("routing")
    assert len(rows) >= 10
    assert all({"id", "message", "expected_intent"} <= set(row) for row in rows)
    with pytest.raises(DatasetError):
        load_dataset("does_not_exist")


# ---------------------------------------------------------------------------
# Assertions + metrics
# ---------------------------------------------------------------------------
def test_checks_collect_assertions():
    checks = Checks()
    assert checks.equals("eq", 1, 1)
    assert checks.contains("contains", "hello world", "WORLD")
    assert checks.missing("missing", "hello", "bye")
    assert checks.no_secrets("clean", "no credentials here")
    assert checks.all_passed
    checks.check("fails", False, "expected failure")
    assert not checks.all_passed


def test_metrics_exclude_skipped_from_denominator():
    results = [
        ScenarioResult("a", "A", "routing", "d", "e", status=Status.PASSED.value, duration_ms=10),
        ScenarioResult("b", "B", "routing", "d", "e", status=Status.PASSED.value, duration_ms=20),
        ScenarioResult("c", "C", "routing", "d", "e", status=Status.FAILED.value, duration_ms=30),
        ScenarioResult("d", "D", "routing", "d", "e", status=Status.SKIPPED.value, skip_reason="n/a"),
    ]
    metrics = calculate_metrics(results)
    assert metrics["total_scenarios"] == 4
    assert metrics["passed"] == 2
    assert metrics["failed"] == 1
    assert metrics["skipped"] == 1
    assert metrics["pass_rate"] == 66.67
    assert metrics["intent_routing_accuracy"] == 66.67
    assert metrics["average_duration_ms"] == 20.0


def test_metrics_unavailable_without_executed_scenarios():
    metrics = calculate_metrics(
        [ScenarioResult("a", "A", "security", "d", "e", status=Status.SKIPPED.value, skip_reason="x")]
    )
    assert metrics["pass_rate"] is None
    assert metrics["security_test_pass_rate"] is None


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
def _summary(tmp_path: Path) -> RunSummary:
    result = ScenarioResult(
        "demo",
        "Demo",
        "output",
        "desc",
        "expected",
        actual="Bearer abcdefghijklmnopqrstuvwxyz",
        status=Status.PASSED.value,
        duration_ms=5,
    )
    return RunSummary(
        run_id="harness-test-run",
        started_at="2026-01-01T00:00:00+00:00",
        finished_at="2026-01-01T00:00:01+00:00",
        provider_mode="mock",
        environment={"python": "3.13", "password": "super-secret", "llm_provider": "mock"},
        selection={"scenario": "demo"},
        results=[result],
        metrics=calculate_metrics([result]),
    )


def test_report_generation_and_sanitisation(tmp_path):
    config = HarnessConfig(report_dir=tmp_path)
    summary = _summary(tmp_path)
    json_file, markdown_file = write_reports(summary, config)
    assert json_file.exists() and markdown_file.exists()

    payload = json.loads(json_file.read_text(encoding="utf-8"))
    assert payload["run_id"] == "harness-test-run"
    assert payload["environment"]["password"] == "[REDACTED]"
    assert "[REDACTED]" in payload["results"][0]["actual"]

    loaded = load_run("harness-test-run", config)
    assert loaded is not None and loaded["summary"]["passed"] == 1
    assert load_run("../escape", config) is None
    assert "Harness Report" in markdown_file.read_text(encoding="utf-8")


def test_sanitize_removes_secret_patterns():
    cleaned = sanitize({"api_key": "sk-abcdefghijklmnopqrstuvwx", "text": "password: hunter2"})
    assert cleaned["api_key"] == "[REDACTED]"
    assert "hunter2" not in cleaned["text"]


# ---------------------------------------------------------------------------
# Real scenario execution
# ---------------------------------------------------------------------------
async def test_single_scenario_runs_against_real_code(tmp_path):
    config = HarnessConfig(report_dir=tmp_path)
    summary = await run_harness(
        scenario="calculator_safe_expression", config=config, verbose=False
    )
    assert summary.results[0].status == Status.PASSED.value
    assert summary.metrics["passed"] == 1
    assert (tmp_path / f"{summary.run_id}.json").exists()
    assert (tmp_path / f"{summary.run_id}.md").exists()


async def test_failed_and_skipped_scenarios_are_reported(tmp_path, monkeypatch):
    import app.harness.runner as runner_module

    async def failing_scenario(_ctx):
        raise RuntimeError("simulated failure")

    async def skip_scenario(ctx):
        return ctx.result(skip_reason="not configured in this environment")

    config = HarnessConfig(report_dir=tmp_path)
    scenarios = [
        RegisteredScenario(
            id="forced_failure",
            name="Forced failure",
            category="output",
            description="demo",
            expected="failure",
            func=failing_scenario,
        ),
        RegisteredScenario(
            id="forced_skip",
            name="Forced skip",
            category="output",
            description="demo",
            expected="skip",
            func=skip_scenario,
        ),
    ]
    monkeypatch.setattr(runner_module, "select_scenarios", lambda **_: scenarios)

    summary = await run_harness(scenario="forced_failure", config=config, verbose=False)
    statuses = {result.scenario_id: result.status for result in summary.results}
    assert statuses == {"forced_failure": "failed", "forced_skip": "skipped"}
    assert summary.metrics["passed"] == 0
    assert summary.metrics["skipped"] == 1
    assert summary.metrics["pass_rate"] == 0.0


def test_cli_execution_writes_a_report(tmp_path, monkeypatch):
    monkeypatch.setenv("HARNESS_REPORT_DIR", str(tmp_path))
    exit_code = runner_main(["--scenario", "calculator_safe_expression", "--quiet"])
    assert exit_code == 0
    reports = list(tmp_path.glob("*.json"))
    assert len(reports) == 1


# ---------------------------------------------------------------------------
# API authentication / authorization / validation
# ---------------------------------------------------------------------------
async def test_harness_run_requires_token(client: AsyncClient):
    response = await client.post("/api/v1/harness/run", json={"suite": "all"})
    assert response.status_code == 401


async def test_harness_run_rejects_non_admin(client: AsyncClient, auth_headers, monkeypatch):
    monkeypatch.setenv("HARNESS_ADMIN_EMAILS", "someone-else@example.com")
    response = await client.post(
        "/api/v1/harness/run", headers=auth_headers, json={"scenario": "calculator_safe_expression"}
    )
    assert response.status_code == 403
    assert response.json()["error_code"] == "HARNESS_FORBIDDEN"


async def test_harness_run_validates_selection(client: AsyncClient, auth_headers, monkeypatch):
    monkeypatch.delenv("HARNESS_ADMIN_EMAILS", raising=False)
    too_many = await client.post(
        "/api/v1/harness/run",
        headers=auth_headers,
        json={"suite": "all", "category": "routing"},
    )
    assert too_many.status_code == 422

    bad_category = await client.post(
        "/api/v1/harness/run", headers=auth_headers, json={"category": "nope"}
    )
    assert bad_category.status_code == 422

    unknown = await client.post(
        "/api/v1/harness/run", headers=auth_headers, json={"scenario": "no_such_scenario"}
    )
    assert unknown.status_code == 422


async def test_harness_run_and_report_via_api(
    client: AsyncClient, auth_headers, monkeypatch, tmp_path
):
    monkeypatch.delenv("HARNESS_ADMIN_EMAILS", raising=False)
    monkeypatch.setenv("HARNESS_REPORT_DIR", str(tmp_path))

    started = await client.post(
        "/api/v1/harness/run",
        headers=auth_headers,
        json={"scenario": "calculator_safe_expression"},
    )
    assert started.status_code == 202
    run_id = started.json()["run_id"]

    detail = None
    for _ in range(100):
        await asyncio.sleep(0.1)
        detail = await client.get(f"/api/v1/harness/runs/{run_id}", headers=auth_headers)
        if detail.json().get("status") not in {"queued", "running"}:
            break
    assert detail is not None
    assert detail.status_code == 200
    assert detail.json()["status"] == "completed"
    assert detail.json()["summary"]["passed"] == 1

    report = await client.get(f"/api/v1/harness/runs/{run_id}/report", headers=auth_headers)
    assert report.status_code == 200
    assert "Harness Report" in report.text

    listing = await client.get("/api/v1/harness/runs", headers=auth_headers)
    assert listing.status_code == 200
    assert any(item["run_id"] == run_id for item in listing.json()["runs"])


async def test_harness_unknown_run_and_invalid_id(client: AsyncClient, auth_headers):
    missing = await client.get("/api/v1/harness/runs/harness-does-not-exist", headers=auth_headers)
    assert missing.status_code == 404
    invalid = await client.get("/api/v1/harness/runs/bad id!", headers=auth_headers)
    assert invalid.status_code == 400


def test_run_store_caps_history():
    store = RunStore()
    from app.harness.run_store import RunRecord

    for index in range(5):
        store.put(RunRecord(run_id=f"r{index}", status="completed", selection={}))
    assert len(store.list(limit=3)) == 3
