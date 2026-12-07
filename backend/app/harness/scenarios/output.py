"""Output-quality scenarios — structural response contracts only.

These checks verify shape, validation and error handling. They do NOT prove
factual correctness; that limitation is documented in evaluation-metrics.md.
"""
from __future__ import annotations

from app.agent.exceptions import AgentResponseValidationError, AgentValidationError
from app.agent.response_validator import ResponseValidator
from app.harness.assertions import Checks
from app.harness.evaluator import evaluate_agent_result
from app.harness.models import Category
from app.harness.scenario_registry import scenario


@scenario(
    id="response_has_required_fields",
    name="Agent responses contain every required field",
    category=Category.OUTPUT,
    description="A real AgentResult must satisfy the documented response contract.",
    expected="evaluate_agent_result reports valid with no problems",
)
async def response_has_required_fields(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db, user_id=user.id, message="Explain what a variable is in programming"
        )
    outcome = evaluate_agent_result(result)
    checks = Checks()
    checks.check("valid_contract", outcome.valid, "; ".join(outcome.problems))
    checks.check("response_non_empty", bool(result.response.strip()), "empty response")
    checks.equals("status_completed", result.status, "completed")
    return ctx.result(checks, actual=f"problems={outcome.problems}")


@scenario(
    id="invalid_agent_response_detected",
    name="Malformed agent results are detected",
    category=Category.OUTPUT,
    description="The evaluator must reject None and structurally broken results.",
    expected="both malformed results are reported invalid",
)
async def invalid_agent_response_detected(ctx):
    none_outcome = evaluate_agent_result(None)

    class Broken:
        success = True
        request_id = 123
        intent = None
        selected_skill = "nope"
        provider = None
        response = ""
        tools_used = "not-a-list"
        execution_time_ms = "fast"
        status = "unknown"
        warnings = None

    broken_outcome = evaluate_agent_result(Broken())
    checks = Checks()
    checks.check("none_invalid", not none_outcome.valid, "None was reported valid")
    checks.check("broken_invalid", not broken_outcome.valid, "broken result was reported valid")
    checks.at_least("problems_reported", len(broken_outcome.problems), 3)
    return ctx.result(checks, actual=f"broken_problems={len(broken_outcome.problems)}")


@scenario(
    id="empty_message_rejected",
    name="Empty user messages are rejected",
    category=Category.OUTPUT,
    description="The orchestrator must reject whitespace-only input before execution.",
    expected="AgentValidationError",
)
async def empty_message_rejected(ctx):
    checks = Checks()
    raised: Exception | None = None
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        try:
            await ctx.orchestrator.handle(db=db, user_id=user.id, message="   ")
        except Exception as exc:  # noqa: BLE001
            raised = exc
    checks.raises("validation_error", raised, AgentValidationError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")


@scenario(
    id="malformed_skill_result_rejected",
    name="Response validator rejects malformed skill output",
    category=Category.OUTPUT,
    description="A None SkillResult must raise a response validation error.",
    expected="AgentResponseValidationError",
)
async def malformed_skill_result_rejected(ctx):
    checks = Checks()
    raised: Exception | None = None
    try:
        ResponseValidator().validate(None, intent="general_question", skill_name="general_question")
    except Exception as exc:  # noqa: BLE001
        raised = exc
    checks.raises("validation_error", raised, AgentResponseValidationError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")


@scenario(
    id="response_length_bounded",
    name="Agent responses stay within the configured bound",
    category=Category.OUTPUT,
    description="A completed response must not exceed the 20k character limit.",
    expected="response length <= 20000",
)
async def response_length_bounded(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db, user_id=user.id, message="Explain what an algorithm is"
        )
    checks = Checks()
    checks.check("within_bound", len(result.response or "") <= 20000, f"length={len(result.response or '')}")
    return ctx.result(checks, actual=f"chars={len(result.response or '')}")


@scenario(
    id="correct_skill_handled_request",
    name="The response records the skill that handled it",
    category=Category.OUTPUT,
    description="The selected skill must match the classified intent.",
    expected="homework_help is handled by homework_helper",
)
async def correct_skill_handled_request(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.orchestrator.handle(
            db=db, user_id=user.id, message="Solve step by step: 3x = 12"
        )
    checks = Checks()
    checks.equals("intent", result.intent, "homework_help")
    checks.equals("skill", result.selected_skill, "homework_helper")
    return ctx.result(checks, actual=f"intent={result.intent}, skill={result.selected_skill}")
