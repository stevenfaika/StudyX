"""Custom skill scenarios — all six study skills against real services."""
from __future__ import annotations

from app.agent.exceptions import AgentError, AgentValidationError
from app.harness.assertions import Checks
from app.harness.models import Category
from app.harness.scenario_registry import scenario

_BIOLOGY_PASSAGE = (
    "Photosynthesis is the process by which green plants convert light energy into "
    "chemical energy. Chlorophyll absorbs light, carbon dioxide and water are combined, "
    "and glucose and oxygen are produced. The light-dependent reactions occur in the "
    "thylakoid membranes, while the Calvin cycle takes place in the stroma."
)

_HISTORY_PASSAGE = (
    "The Industrial Revolution began in Britain in the late eighteenth century. "
    "Steam engines powered factories, railways connected cities, and rural workers "
    "moved into urban centres. These changes transformed economies and societies, "
    "creating both new wealth and new social problems."
)


@scenario(
    id="homework_skill_executes",
    name="Homework skill runs end to end",
    category=Category.SKILLS,
    description="The homework helper must handle a real request and return a response.",
    expected="success=True, status=completed, skill=homework_helper, non-empty response",
)
async def homework_skill_executes(ctx):
    checks = Checks()
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db,
            user_id=user.id,
            message="Solve step by step: 2x + 5 = 17",
        )
    checks.equals("skill_selected", result.selected_skill, "homework_helper")
    checks.check("success", result.success, f"status={result.status}")
    checks.equals("status_completed", result.status, "completed")
    checks.at_least("response_length", len(result.response or ""), 20)
    return ctx.result(checks, actual=f"status={result.status}, chars={len(result.response or '')}")


@scenario(
    id="notes_skill_executes_with_source",
    name="Notes skill generates and saves notes",
    category=Category.SKILLS,
    description="Notes generation from supplied material must succeed and persist a note.",
    expected="success=True and a saved note reference in the response",
)
async def notes_skill_executes_with_source(ctx):
    checks = Checks()
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db,
            user_id=user.id,
            message="Generate study notes from this passage about photosynthesis",
            options={"source_text": _BIOLOGY_PASSAGE, "topic": "Photosynthesis"},
        )
    checks.equals("skill_selected", result.selected_skill, "ai_notes")
    checks.check("success", result.success, f"status={result.status}")
    checks.contains("note_saved", result.response, "Saved as note #")
    return ctx.result(checks, actual=f"status={result.status}")


@scenario(
    id="notes_skill_rejects_missing_material",
    name="Notes skill refuses to invent content",
    category=Category.SKILLS,
    description="Without source material the notes skill must fail honestly, not fabricate.",
    expected="success=False with an explanatory error response",
)
async def notes_skill_rejects_missing_material(ctx):
    checks = Checks()
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db,
            user_id=user.id,
            message="Generate study notes",
        )
    checks.check("did_not_succeed", not result.success, f"status={result.status}")
    checks.equals("status_error", result.status, "error")
    checks.contains("explains_requirement", result.response, "study material")
    return ctx.result(checks, actual=f"status={result.status}")


@scenario(
    id="flashcard_skill_executes_with_source",
    name="Flashcard skill creates cards",
    category=Category.SKILLS,
    description="Flashcard generation from material must persist cards and report the set.",
    expected="success=True and a flashcard set id in the response",
)
async def flashcard_skill_executes_with_source(ctx):
    checks = Checks()
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db,
            user_id=user.id,
            message="Create flashcards from this passage",
            options={"source_text": _BIOLOGY_PASSAGE, "count": 2},
        )
    checks.equals("skill_selected", result.selected_skill, "flashcards")
    checks.check("success", result.success, f"status={result.status}")
    checks.contains("set_saved", result.response, "flashcards")
    return ctx.result(checks, actual=f"status={result.status}")


@scenario(
    id="test_prep_skill_executes_with_source",
    name="Test-prep skill generates a quiz",
    category=Category.SKILLS,
    description="Quiz generation from material must persist questions and return them.",
    expected="success=True and a practice quiz header in the response",
)
async def test_prep_skill_executes_with_source(ctx):
    checks = Checks()
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db,
            user_id=user.id,
            message="Quiz me on this history passage",
            options={"source_text": _HISTORY_PASSAGE, "count": 2},
        )
    checks.equals("skill_selected", result.selected_skill, "test_prep")
    checks.check("success", result.success, f"status={result.status}")
    checks.contains("quiz_created", result.response, "Practice quiz")
    return ctx.result(checks, actual=f"status={result.status}")


@scenario(
    id="study_planner_skill_creates_plan",
    name="Study planner creates a saved plan",
    category=Category.SKILLS,
    description="The planner must build and persist a day-by-day plan for real subjects.",
    expected="success=True and a study plan header in the response",
)
async def study_planner_skill_creates_plan(ctx):
    checks = Checks()
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db,
            user_id=user.id,
            message="Create a study plan for calculus in 7 days",
            options={"subjects": ["Calculus"], "deadline": 7, "daily_hours": 2},
        )
    checks.equals("skill_selected", result.selected_skill, "study_planner")
    checks.check("success", result.success, f"status={result.status}")
    checks.contains("plan_created", result.response, "Study plan created")
    return ctx.result(checks, actual=f"status={result.status}")


@scenario(
    id="progress_skill_handles_insufficient_data",
    name="Progress skill reports missing data honestly",
    category=Category.SKILLS,
    description="With no records the progress skill must say so instead of estimating.",
    expected="success=True and an explicit 'not enough data' message",
)
async def progress_skill_handles_insufficient_data(ctx):
    checks = Checks()
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db,
            user_id=user.id,
            message="How am I doing? Show my progress and weak areas",
        )
    checks.equals("skill_selected", result.selected_skill, "progress_analysis")
    checks.check("success", result.success, f"status={result.status}")
    checks.contains("states_missing_data", result.response, "Not enough data")
    return ctx.result(checks, actual=f"status={result.status}")


@scenario(
    id="skill_invalid_input_rejected",
    name="Empty request is rejected",
    category=Category.SKILLS,
    description="An empty message must raise a validation error, never be processed.",
    expected="AgentValidationError raised",
)
async def skill_invalid_input_rejected(ctx):
    checks = Checks()
    raised: Exception | None = None
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        try:
            await ctx.orchestrator.handle(db=db, user_id=user.id, message="   ")
        except Exception as exc:  # noqa: BLE001 — the assertion records the type
            raised = exc
    checks.raises("validation_error", raised, AgentValidationError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")
