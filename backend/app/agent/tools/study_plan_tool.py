"""StudyPlanTool — builds and manages a user's study plans and tasks."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from pydantic import Field
from sqlalchemy import select

from app.agent.exceptions import AgentValidationError
from app.agent.tool_registry import BaseTool
from app.agent.tools.common import DbToolInput, require_db, require_user_id
from app.models import StudyPlan
from app.repositories.resource_repositories import PlannerRepository

_TASK_TYPES = ("review_notes", "do_flashcards", "take_quiz")
_TASK_LABELS = {
    "review_notes": "review notes",
    "do_flashcards": "flashcard recall",
    "take_quiz": "practice quiz",
}
_MAX_HORIZON_DAYS = 60
_MAX_SUBJECTS = 5


class StudyPlanInput(DbToolInput):
    action: Literal["create", "list", "get", "complete_task"] = "create"
    subjects: list[str] | None = None
    exam_date: date | None = None
    daily_minutes: int = Field(default=120, ge=30, le=960)
    difficulty: int = Field(default=3, ge=1, le=5)
    goal: str | None = Field(default=None, max_length=500)
    plan_id: int | None = Field(default=None, ge=1)
    task_id: int | None = Field(default=None, ge=1)


class StudyPlanTool(BaseTool):
    name = "study_plan_tool"
    description = (
        "Creates day-by-day study plans and tasks within a daily time budget, "
        "lists plans, and marks tasks complete for the authenticated student."
    )
    input_schema = StudyPlanInput
    timeout_seconds = 20.0

    async def run(self, payload: StudyPlanInput) -> dict:
        db = require_db(payload)
        user_id = require_user_id(payload)
        repo = PlannerRepository(db)

        if payload.action == "create":
            return await self._create(repo, payload, user_id)
        if payload.action == "list":
            return await self._list(repo, user_id)
        if payload.action == "get":
            return await self._get(db, payload, user_id)
        if payload.action == "complete_task":
            if payload.task_id is None:
                raise AgentValidationError("'task_id' is required.")
            task = await repo.get_task(payload.task_id, user_id)
            if task is None:
                raise AgentValidationError(
                    "That study task does not exist for the authenticated student."
                )
            await repo.update_task_status(task, "completed")
            await db.flush()
            return {"task_id": task.id, "status": task.status}
        raise AgentValidationError(f"Unknown study plan action '{payload.action}'.")

    # ------------------------------------------------------------------
    async def _create(self, repo: PlannerRepository, payload: StudyPlanInput, user_id: int) -> dict:
        subjects = [
            str(subject).strip() for subject in (payload.subjects or []) if str(subject).strip()
        ][:_MAX_SUBJECTS]
        if not subjects:
            raise AgentValidationError("At least one subject is required.")
        if payload.exam_date is None:
            raise AgentValidationError("An exam date is required.")

        today = date.today()
        horizon = max(1, (payload.exam_date - today).days + 1)
        horizon = min(horizon, _MAX_HORIZON_DAYS)
        daily_minutes = payload.daily_minutes

        plans = []
        for subject in subjects:
            plan = await repo.upsert_plan(
                user_id=user_id,
                exam_date=payload.exam_date,
                course_name=subject[:100],
                difficulty=payload.difficulty,
            )
            await repo.delete_plan_tasks(plan.id)
            plans.append(plan)

        ordered = sorted(plans, key=lambda plan: (plan.exam_date, -plan.difficulty))
        scheduled: dict[str, list[dict]] = {}

        for offset in range(horizon):
            day = today + timedelta(days=offset)
            remaining = daily_minutes
            eligible = [plan for plan in ordered if plan.exam_date >= day]
            if not eligible:
                continue
            base = max(20, min(60, daily_minutes // len(eligible)))
            for index, plan in enumerate(eligible):
                duration = min(base, remaining)
                if duration < 20:
                    break
                task_type = _TASK_TYPES[(index + offset) % len(_TASK_TYPES)]
                days_left = max(0, (plan.exam_date - day).days)
                title = f"{plan.course_name} — {_TASK_LABELS[task_type]} (D-{days_left})"[:255]
                task = await repo.add_task(
                    user_id=user_id,
                    study_plan_id=plan.id,
                    task_date=day,
                    task_type=task_type,
                    title=title,
                    duration_minutes=duration,
                )
                scheduled.setdefault(day.isoformat(), []).append(
                    {
                        "task_id": task.id,
                        "plan_id": plan.id,
                        "title": title,
                        "duration_minutes": duration,
                        "task_type": task_type,
                    }
                )
                remaining -= duration

        await repo.db.flush()

        weeks: dict[int, list[str]] = {}
        for day_text in scheduled:
            day = date.fromisoformat(day_text)
            week = ((day - today).days // 7) + 1
            weeks.setdefault(week, []).append(day_text)

        return {
            "plans": [
                {
                    "plan_id": plan.id,
                    "course": plan.course_name,
                    "exam_date": plan.exam_date.isoformat(),
                    "difficulty": plan.difficulty,
                }
                for plan in plans
            ],
            "scheduled": scheduled,
            "scheduled_days": len(scheduled),
            "total_tasks": sum(len(items) for items in scheduled.values()),
            "daily_minutes": daily_minutes,
            "horizon_days": horizon,
            "weeks": [
                {"week": week, "dates": sorted(dates)} for week, dates in sorted(weeks.items())
            ],
            "goal": payload.goal,
        }

    async def _list(self, repo: PlannerRepository, user_id: int) -> dict:
        plans = await repo.list_active_plans(user_id)
        payload: list[dict] = []
        for plan in plans:
            tasks = await repo.list_tasks_for_user(user_id, plan_id=plan.id)
            payload.append(
                {
                    "plan_id": plan.id,
                    "course": plan.course_name,
                    "exam_date": plan.exam_date.isoformat(),
                    "difficulty": plan.difficulty,
                    "tasks_total": len(tasks),
                    "tasks_completed": sum(1 for task in tasks if task.status == "completed"),
                }
            )
        return {"plans": payload}

    async def _get(self, db, payload: StudyPlanInput, user_id: int) -> dict:
        if payload.plan_id is None:
            raise AgentValidationError("'plan_id' is required.")
        stmt = select(StudyPlan).where(
            StudyPlan.id == payload.plan_id, StudyPlan.user_id == user_id
        )
        plan = (await db.execute(stmt)).scalar_one_or_none()
        if plan is None:
            raise AgentValidationError(
                "That study plan does not exist for the authenticated student."
            )
        tasks = await PlannerRepository(db).list_tasks_for_user(user_id, plan_id=plan.id)
        return {
            "plan_id": plan.id,
            "course": plan.course_name,
            "exam_date": plan.exam_date.isoformat(),
            "difficulty": plan.difficulty,
            "tasks": [
                {
                    "task_id": task.id,
                    "date": task.task_date.isoformat(),
                    "title": task.title,
                    "duration_minutes": task.duration_minutes,
                    "status": task.status,
                }
                for task in tasks
            ],
        }
