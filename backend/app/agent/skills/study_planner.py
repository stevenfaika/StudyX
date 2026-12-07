"""Skill 5 — personalized study planning.

Builds day-by-day schedules from subjects, a deadline, and a daily time budget.
Tasks are always persisted for the authenticated student and the scheduler
never allocates more minutes per day than the student said they have.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone

from app.agent.context import SkillContext
from app.agent.exceptions import LLMProviderError, AgentValidationError
from app.agent.intent_classifier import Intents
from app.agent.skill_registry import BaseSkill
from app.agent.skills.common import (
    call_llm,
    call_tool,
    memory_source_refs,
    used_tools,
)
from app.agent.state import SkillResult
from app.agent.tools.study_plan_tool import StudyPlanTool
from app.core.config import get_settings
from app.repositories.user_repository import UserRepository

_DAYS_RE = re.compile(r"(?:in|within|after)?\s*(\d+)\s*days?\b", re.IGNORECASE)
_HOURS_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)(?:\s*(?:a|per|each))?\s*day", re.IGNORECASE
)
_SUBJECTS_RE = re.compile(
    r"\b(?:for|on|in)\s+([A-Za-z][A-Za-z0-9 &,'()/\-]{2,80})", re.IGNORECASE
)
_MAX_HORIZON_DAYS = 60
_MAX_SUBJECTS = 5


class StudyPlannerSkill(BaseSkill):
    name = "study_planner"
    description = (
        "Creates a realistic day-by-day study plan from subjects, a deadline, "
        "and the student's available daily time, then saves it as plans + tasks."
    )
    supported_intents = (Intents.CREATE_STUDY_PLAN,)

    def validate_input(self, message: str) -> None:
        super().validate_input(message)

    async def execute(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        action = str(options.get("action") or "generate").strip().lower()
        if action == "generate":
            return await self._generate(context)
        if action == "list":
            return await self._list(context)
        if action == "complete_task":
            return await self._complete_task(context)
        raise AgentValidationError(
            f"Unknown planner action '{action}'. Use generate, list, or complete_task."
        )

    # ------------------------------------------------------------------
    # Generate
    # ------------------------------------------------------------------
    async def _generate(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        warnings: list[str] = []

        exam_date, deadline_assumed = self._resolve_deadline(context)
        if deadline_assumed:
            warnings.append("No deadline supplied; I assumed a 7-day horizon.")
        daily_hours, hours_assumed = await self._resolve_daily_hours(context)
        if hours_assumed:
            warnings.append(
                f"No daily time supplied; I used your profile setting of {daily_hours:g} hour(s)."
            )
        subjects, subjects_assumed = await self._resolve_subjects(context)
        if subjects_assumed:
            warnings.append("No subjects supplied; I planned a general review block.")

        weak_topics = self._weak_topics_from_memory(context)
        if weak_topics:
            warnings.append(
                "Your saved progress records flagged weak topics; they are listed as focus areas."
            )

        goal = str(options.get("goal") or "").strip()

        difficulty = options.get("difficulty", 3)
        try:
            difficulty = max(1, min(5, int(difficulty)))
        except (TypeError, ValueError):
            difficulty = 3

        today = datetime.now(timezone.utc).date()
        raw_days = max(1, (exam_date - today).days + 1)
        horizon_days = min(raw_days, _MAX_HORIZON_DAYS)
        if raw_days > _MAX_HORIZON_DAYS:
            warnings.append(
                f"The deadline is {raw_days} days away; the plan covers the next "
                f"{_MAX_HORIZON_DAYS} days."
            )
        daily_minutes = max(30, int(daily_hours * 60))

        data = await call_tool(
            context,
            "study_plan_tool",
            {
                "user_id": context.user_id,
                "db": context.db,
                "action": "create",
                "subjects": subjects,
                "exam_date": exam_date,
                "daily_minutes": daily_minutes,
                "difficulty": difficulty,
                "goal": goal,
            },
            fallback_tool=StudyPlanTool(),
        )
        plans = data["plans"]
        scheduled = data["scheduled"]
        horizon_days = data["horizon_days"]

        rationale = self._deterministic_rationale(
            today, exam_date, horizon_days, daily_minutes, difficulty, goal
        )
        if context.llm.name != "mock":
            try:
                _, response = await call_llm(
                    context,
                    extra_instructions=(
                        "Write a short (max 80 words) rationale for this study plan. "
                        "Only use the supplied facts; do not invent deadlines or hours. "
                        f"Facts: horizon {horizon_days} days, deadline {exam_date.isoformat()}, "
                        f"daily budget {daily_minutes} minutes, subjects {', '.join(subjects)}, "
                        f"difficulty {difficulty}/5, student goal: {goal or 'not supplied'}."
                    ),
                    temperature=0.3,
                )
                rationale = response.text.strip() or rationale
            except LLMProviderError:
                warnings.append(
                    "The LLM rationale was unavailable; the deterministic rationale is shown."
                )

        lines = [
            "## Study plan created",
            f"- Horizon: {horizon_days} day(s), from {today.isoformat()} to {exam_date.isoformat()}",
            f"- Daily budget: {daily_minutes} minutes (no day is scheduled above this)",
            f"- Difficulty: {difficulty}/5",
        ]
        if goal:
            lines.append(f"- Goal: {goal}")
        if weak_topics:
            lines.append(f"- Focus areas from your records: {', '.join(weak_topics[:5])}")
        lines += [
            "",
            rationale,
            "",
        ]

        shown_days = sorted(scheduled.keys())[:21]
        for day_text in shown_days:
            minutes = sum(item["duration_minutes"] for item in scheduled[day_text])
            lines.append(f"### {day_text} — {minutes} min")
            for item in scheduled[day_text]:
                lines.append(f"- {item['title']} ({item['duration_minutes']} min)")
        if len(scheduled) > len(shown_days):
            lines.append("")
            lines.append(
                f"_Showing the first {len(shown_days)} days; the remaining "
                f"{len(scheduled) - len(shown_days)} day(s) are saved in the database._"
            )

        lines += [
            "",
            "Mark a task complete with `options: {\"action\": \"complete_task\", \"task_id\": N}`.",
        ]

        return SkillResult(
            text="\n".join(lines),
            source_refs=memory_source_refs(context),
            warnings=warnings,
            metadata={
                "plans": plans,
                "total_tasks": data["total_tasks"],
                "scheduled_days": data["scheduled_days"],
                "daily_minutes": daily_minutes,
                "goal": goal or None,
                "focus_topics": weak_topics,
                "personalized": bool(weak_topics) or not subjects_assumed,
                "deadline_assumed": deadline_assumed,
                "hours_assumed": hours_assumed,
                "subjects_assumed": subjects_assumed,
                "provider": context.llm.name,
                "weeks": data.get("weeks", []),
            },
            tools_used=used_tools(context, "study_plan_tool"),
        )

    # ------------------------------------------------------------------
    # List / complete
    # ------------------------------------------------------------------
    async def _list(self, context: SkillContext) -> SkillResult:
        data = await call_tool(
            context,
            "study_plan_tool",
            {"user_id": context.user_id, "db": context.db, "action": "list"},
            fallback_tool=StudyPlanTool(),
        )
        plans = data["plans"]
        if not plans:
            return SkillResult(
                text="You have no active study plans yet. Ask me to create one.",
                metadata={"plans": 0},
                tools_used=used_tools(context, "study_plan_tool"),
            )

        lines = [f"You have {len(plans)} active study plan(s):", ""]
        total_tasks = 0
        for plan in plans:
            total_tasks += plan["tasks_total"]
            lines.append(
                f"- Plan #{plan['plan_id']}: {plan['course']}, exam {plan['exam_date']}, "
                f"difficulty {plan['difficulty']}/5, "
                f"{plan['tasks_completed']}/{plan['tasks_total']} tasks completed"
            )
        return SkillResult(
            text="\n".join(lines),
            metadata={"plans": len(plans), "tasks": total_tasks},
            tools_used=used_tools(context, "study_plan_tool"),
        )

    async def _complete_task(self, context: SkillContext) -> SkillResult:
        task_id = (context.options or {}).get("task_id")
        if task_id is None:
            raise AgentValidationError("Completing a task requires 'task_id'.")
        data = await call_tool(
            context,
            "study_plan_tool",
            {
                "user_id": context.user_id,
                "db": context.db,
                "action": "complete_task",
                "task_id": int(task_id),
            },
            fallback_tool=StudyPlanTool(),
        )
        return SkillResult(
            text=f"Task #{data['task_id']} is marked {data['status']}.",
            metadata={"task_id": data["task_id"], "status": data["status"]},
            tools_used=used_tools(context, "study_plan_tool"),
        )

    # ------------------------------------------------------------------
    # Input parsing
    # ------------------------------------------------------------------
    def _resolve_deadline(self, context: SkillContext) -> tuple[date, bool]:
        today = datetime.now(timezone.utc).date()
        value = (context.options or {}).get("deadline")

        if value is not None:
            if isinstance(value, datetime):
                return value.date(), False
            if isinstance(value, date):
                return value, False
            if isinstance(value, int):
                return today + timedelta(days=max(1, value)), False
            text = str(value).strip()
            if text.isdigit():
                return today + timedelta(days=max(1, int(text))), False
            try:
                return date.fromisoformat(text), False
            except ValueError:
                match = _DAYS_RE.search(text)
                if match:
                    return today + timedelta(days=max(1, int(match.group(1)))), False

        match = _DAYS_RE.search(context.message)
        if match:
            return today + timedelta(days=max(1, int(match.group(1)))), False
        return today + timedelta(days=7), True

    async def _resolve_daily_hours(self, context: SkillContext) -> tuple[float, bool]:
        value = (context.options or {}).get("daily_hours")
        if value is not None:
            try:
                return max(0.5, min(16.0, float(value))), False
            except (TypeError, ValueError):
                pass
        match = _HOURS_RE.search(context.message)
        if match:
            return max(0.5, min(16.0, float(match.group(1)))), False
        # Real student preference before the global default.
        if context.db is not None:
            try:
                profile = await UserRepository(context.db).get_profile(context.user_id)
                if profile is not None and profile.daily_study_hours:
                    return max(0.5, min(16.0, float(profile.daily_study_hours))), True
            except Exception:  # noqa: BLE001 — fall back to config
                pass
        return float(get_settings().DAILY_STUDY_HOURS_DEFAULT), True

    async def _resolve_subjects(self, context: SkillContext) -> tuple[list[str], bool]:
        value = (context.options or {}).get("subjects")
        if value:
            if isinstance(value, str):
                parts = re.split(r",|;|/|\band\b", value)
            elif isinstance(value, (list, tuple)):
                parts = [str(item) for item in value]
            else:
                parts = [str(value)]
            cleaned = [part.strip(" .") for part in parts if part and part.strip(" .")]
            if cleaned:
                return cleaned[:_MAX_SUBJECTS], False

        match = _SUBJECTS_RE.search(context.message)
        if match:
            raw = re.split(
                r"\b(?:within|over|by|before|with|using)\b", match.group(1), flags=re.IGNORECASE
            )[0]
            parts = re.split(r",|;|/|\band\b", raw)
            cleaned = [part.strip(" .") for part in parts if part.strip(" .")]
            cleaned = [
                part
                for part in cleaned
                if part.lower() not in {"my finals", "finals", "final exam", "my exams", "exams"}
            ]
            if cleaned:
                return cleaned[:_MAX_SUBJECTS], False

        # Saved academic-context / profile memories supply real subjects.
        from_memory: list[str] = []
        for item in context.memory:
            if item.memory_type in {"academic_context", "profile"} and (item.subject or "").strip():
                subject = item.subject.strip()
                if subject.casefold() not in {existing.casefold() for existing in from_memory}:
                    from_memory.append(subject)
        if from_memory:
            return from_memory[:_MAX_SUBJECTS], False

        return ["General Study"], True

    @staticmethod
    def _weak_topics_from_memory(context: SkillContext) -> list[str]:
        topics: list[str] = []
        for item in context.memory:
            if item.memory_type != "progress":
                continue
            marker = "Weak topics:"
            if marker in item.content:
                segment = item.content.split(marker, 1)[1].split("|", 1)[0]
                for topic in segment.split(","):
                    cleaned = topic.strip()
                    if cleaned and cleaned not in topics:
                        topics.append(cleaned)
        return topics[:5]

    @staticmethod
    def _deterministic_rationale(
        today: date,
        exam_date: date,
        horizon_days: int,
        daily_minutes: int,
        difficulty: int,
        goal: str = "",
    ) -> str:
        rationale = (
            f"This plan spreads work across {horizon_days} day(s) from "
            f"{today.isoformat()} to {exam_date.isoformat()}, using at most "
            f"{daily_minutes} minutes per day. Earlier deadlines are scheduled "
            f"first and the most difficult subjects receive the earliest blocks. "
            f"Difficulty is set to {difficulty}/5."
        )
        if goal:
            rationale += f" Student goal: {goal}."
        return rationale
