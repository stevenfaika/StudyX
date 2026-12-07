"""Harness API — authenticated access with an administrator-only execution gate.

Reading previous results requires authentication; starting a run additionally
requires an allow-listed administrator (``HARNESS_ADMIN_EMAILS``). When the
allow-list is empty, only the earliest registered account is treated as the
bootstrap administrator. Every other account is denied — never all users.
"""
from __future__ import annotations

import asyncio
import re

from fastapi import APIRouter, Depends, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.harness.configuration import get_harness_config
from app.harness.models import ALL_CATEGORIES
from app.harness.report_generator import list_runs, load_run, markdown_path
from app.harness.run_store import RunRecord, run_store
from app.harness.runner import run_from_api, select_scenarios
from app.models import User
from app.routers.deps import get_current_user
from app.utils.errors import AppError

router = APIRouter(prefix="/api/v1/harness", tags=["harness"])

_RUN_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")


class HarnessRunRequest(BaseModel):
    """Exactly one selector must be supplied."""

    suite: str | None = Field(default=None, description='Use "all" to run every scenario.')
    category: str | None = Field(default=None, description="One evaluation category.")
    scenario: str | None = Field(default=None, max_length=100, description="One scenario id.")


# ----------------------------------------------------------------------
# Authorization
# ----------------------------------------------------------------------
async def require_harness_admin(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    config = get_harness_config()
    if not config.enabled:
        raise AppError(
            status.HTTP_403_FORBIDDEN,
            "The evaluation harness is disabled on this server.",
            error_code="HARNESS_DISABLED",
        )
    if config.is_admin_email(current_user.email):
        return current_user
    if not config.admin_emails:
        # Bootstrap fallback: the earliest registered account only.
        first_id = (
            await db.execute(select(User.id).order_by(User.id.asc()).limit(1))
        ).scalar_one_or_none()
        if first_id == current_user.id:
            return current_user
    raise AppError(
        status.HTTP_403_FORBIDDEN,
        "Harness execution is restricted to authorized administrators.",
        error_code="HARNESS_FORBIDDEN",
    )


# ----------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------
@router.post("/run", status_code=status.HTTP_202_ACCEPTED)
async def start_harness_run(
    body: HarnessRunRequest,
    current_user: User = Depends(require_harness_admin),
):
    selectors = [value for value in (body.suite, body.category, body.scenario) if value]
    if len(selectors) != 1:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Provide exactly one of 'suite', 'category' or 'scenario'.",
            error_code="HARNESS_SELECTION_INVALID",
        )
    if body.category and body.category not in ALL_CATEGORIES:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"Unknown category '{body.category}'. Choose one of: {', '.join(ALL_CATEGORIES)}.",
            error_code="HARNESS_CATEGORY_INVALID",
        )
    if body.suite and body.suite != "all":
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "The only supported suite is 'all'.",
            error_code="HARNESS_SUITE_INVALID",
        )

    try:
        scenarios = select_scenarios(
            suite=body.suite, category=body.category, scenario=body.scenario
        )
    except ValueError as exc:
        raise AppError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            str(exc),
            error_code="HARNESS_SELECTION_INVALID",
        ) from exc

    from app.harness.models import new_run_id

    run_id = new_run_id()
    selection = {
        key: value
        for key, value in {
            "suite": body.suite,
            "category": body.category,
            "scenario": body.scenario,
        }.items()
        if value is not None
    }
    selection["scenario_count"] = len(scenarios)
    record = RunRecord(run_id=run_id, status="queued", selection=selection)
    run_store.put(record)

    # Background execution keeps the request fast and never blocks normal API traffic.
    asyncio.create_task(
        run_from_api(
            run_id=run_id,
            suite=body.suite,
            category=body.category,
            scenario=body.scenario,
            config=get_harness_config(),
        )
    )
    return {"run_id": run_id, "status": "queued", "selection": selection}


@router.get("/runs")
async def list_harness_runs(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
):
    limit = max(1, min(limit, 100))
    config = get_harness_config()
    merged: dict[str, dict] = {}
    for item in list_runs(config, limit=limit):
        merged[item["run_id"]] = item
    for record in run_store.list(limit=limit):
        merged[record.run_id] = {**merged.get(record.run_id, {}), **record.to_dict()}
    ordered = sorted(
        merged.values(),
        key=lambda item: item.get("started_at") or "",
        reverse=True,
    )
    return {"runs": ordered[:limit]}


@router.get("/runs/{run_id}")
async def get_harness_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
):
    if not _RUN_ID_RE.match(run_id):
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "Invalid run id.",
            error_code="HARNESS_RUN_ID_INVALID",
        )
    record = run_store.get(run_id)
    if record is not None and record.summary:
        return record.summary
    config = get_harness_config()
    stored = load_run(run_id, config)
    if stored is not None:
        return stored
    if record is not None:
        return record.to_dict()
    raise AppError(
        status.HTTP_404_NOT_FOUND,
        "Evaluation run not found.",
        error_code="HARNESS_RUN_NOT_FOUND",
    )


@router.get("/runs/{run_id}/report")
async def get_harness_report(
    run_id: str,
    current_user: User = Depends(get_current_user),
):
    if not _RUN_ID_RE.match(run_id):
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "Invalid run id.",
            error_code="HARNESS_RUN_ID_INVALID",
        )
    path = markdown_path(get_harness_config(), run_id)
    if not path.exists():
        raise AppError(
            status.HTTP_404_NOT_FOUND,
            "No Markdown report exists for that run.",
            error_code="HARNESS_REPORT_NOT_FOUND",
        )
    return Response(
        content=path.read_text(encoding="utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'inline; filename="{run_id}.md"'},
    )
