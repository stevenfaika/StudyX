"""Tool execution scenarios — all nine tools, including honest unavailable paths."""
from __future__ import annotations

from app.agent.exceptions import AgentValidationError, SkillUnavailableError
from app.harness.assertions import Checks
from app.harness.models import Category
from app.harness.scenario_registry import scenario

EXPECTED_TOOLS = {
    "pdf_reader",
    "document_search",
    "calculator",
    "web_search",
    "flashcard_tool",
    "quiz_generator",
    "study_plan_tool",
    "progress_db",
    "file_manager",
}


@scenario(
    id="tool_registry_registers_nine_tools",
    name="All nine tools are registered",
    category=Category.TOOLS,
    description="The real tool registry must expose exactly the nine product tools.",
    expected="registry contains all nine named tools",
)
async def tool_registry_registers_nine_tools(ctx):
    names = {info.name for info in ctx.tool_registry.list_tools()}
    checks = Checks()
    checks.equals("tool_count", len(names), 9)
    checks.check("all_expected_present", EXPECTED_TOOLS.issubset(names), f"missing={sorted(EXPECTED_TOOLS - names)}")
    return ctx.result(checks, actual=f"tools={sorted(names)}")


@scenario(
    id="calculator_safe_expression",
    name="Calculator evaluates safe arithmetic",
    category=Category.TOOLS,
    description="The calculator must evaluate a normal arithmetic expression correctly.",
    expected="2 + 3 * 4 = 14",
)
async def calculator_safe_expression(ctx):
    result = await ctx.tool_registry.execute("calculator", {"expression": "2 + 3 * 4"})
    checks = Checks()
    checks.equals("result_value", result.get("result"), 14)
    checks.equals("value_type", result.get("value_type"), "int")
    return ctx.result(checks, actual=f"result={result.get('result')}")


@scenario(
    id="calculator_unsafe_expression",
    name="Calculator rejects unsafe expressions",
    category=Category.TOOLS,
    description="Code execution attempts must raise a validation error.",
    expected="AgentValidationError for a non-arithmetic expression",
)
async def calculator_unsafe_expression(ctx):
    checks = Checks()
    raised: Exception | None = None
    try:
        await ctx.tool_registry.execute(
            "calculator", {"expression": "__import__('os').system('echo hacked')"}
        )
    except Exception as exc:  # noqa: BLE001
        raised = exc
    checks.raises("raises_validation_error", raised, AgentValidationError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")


@scenario(
    id="pdf_reader_requires_document",
    name="PDF reader rejects a request without a document",
    category=Category.TOOLS,
    description="The PDF reader must validate that a document or path is supplied.",
    expected="AgentValidationError",
)
async def pdf_reader_requires_document(ctx):
    checks = Checks()
    raised: Exception | None = None
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        try:
            await ctx.tool_registry.execute("pdf_reader", {"user_id": user.id, "db": db})
        except Exception as exc:  # noqa: BLE001
            raised = exc
    checks.raises("raises_validation_error", raised, AgentValidationError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")


@scenario(
    id="document_search_no_documents",
    name="Document search handles an empty library",
    category=Category.TOOLS,
    description="With no uploaded documents the tool must return an empty, clear result.",
    expected="results=[] and a message explaining no documents exist",
)
async def document_search_no_documents(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.tool_registry.execute(
            "document_search", {"user_id": user.id, "db": db, "query": "photosynthesis"}
        )
    checks = Checks()
    checks.equals("no_results", result.get("results"), [])
    checks.equals("searched_zero", result.get("searched_documents"), 0)
    checks.contains("explains_empty", result.get("message", ""), "No documents")
    return ctx.result(checks, actual=f"count={result.get('count')}")


@scenario(
    id="web_search_reports_unavailable",
    name="Web search is honest when unconfigured",
    category=Category.TOOLS,
    description="Without a search provider the tool must report unavailable, never fake results.",
    expected="available=False reported as SKIPPED, or real results when a provider is configured",
)
async def web_search_reports_unavailable(ctx):
    result = await ctx.tool_registry.execute("web_search", {"query": "photosynthesis"})
    if not result.get("available"):
        return ctx.result(
            actual=f"available=False provider={result.get('provider')}",
            skip_reason=result.get("message") or "Web search provider is not configured.",
        )
    checks = Checks()
    checks.check("available", True)
    checks.check("results_is_list", isinstance(result.get("results"), list), "results must be a list")
    return ctx.result(checks, actual=f"available=True count={result.get('count')}")


@scenario(
    id="flashcard_tool_create_and_list",
    name="Flashcard tool creates and lists sets",
    category=Category.TOOLS,
    description="Real persistence of a flashcard set must be visible through list_sets.",
    expected="created=1 and one set returned for the same student",
)
async def flashcard_tool_create_and_list(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        created = await ctx.tool_registry.execute(
            "flashcard_tool",
            {
                "user_id": user.id,
                "db": db,
                "action": "create",
                "title": "Harness Cards",
                "cards": [{"front": "What is 2+2?", "back": "4"}],
            },
        )
        listed = await ctx.tool_registry.execute(
            "flashcard_tool", {"user_id": user.id, "db": db, "action": "list_sets"}
        )
    checks = Checks()
    checks.equals("one_card_created", created.get("created"), 1)
    checks.equals("one_set_listed", listed.get("total"), 1)
    checks.equals("set_title", listed.get("sets", [{}])[0].get("title"), "Harness Cards")
    return ctx.result(checks, actual=f"created={created.get('created')}, total={listed.get('total')}")


@scenario(
    id="quiz_generator_requires_material",
    name="Quiz generator refuses topic-only generation with mock",
    category=Category.TOOLS,
    description="With MockProvider and no real material the tool must refuse, not invent questions.",
    expected="SkillUnavailableError with MockProvider; skipped otherwise",
)
async def quiz_generator_requires_material(ctx):
    if ctx.provider.name != "mock":
        return ctx.result(
            actual=f"provider={ctx.provider.name}",
            skip_reason="This scenario verifies deterministic MockProvider behaviour only.",
        )
    checks = Checks()
    raised: Exception | None = None
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        tool = ctx.tool_registry.get("quiz_generator")
        payload = await tool.validate_input(
            {
                "user_id": user.id,
                "db": db,
                "action": "generate",
                "source_text": "too short",
                "count": 2,
            }
        )
        try:
            await tool.run(payload)
        except Exception as exc:  # noqa: BLE001
            raised = exc
    checks.raises("raises_unavailable", raised, SkillUnavailableError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")


@scenario(
    id="study_plan_tool_requires_subject",
    name="Study plan tool validates its input",
    category=Category.TOOLS,
    description="Creating a plan without subjects must raise a validation error.",
    expected="AgentValidationError",
)
async def study_plan_tool_requires_subject(ctx):
    checks = Checks()
    raised: Exception | None = None
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        try:
            await ctx.tool_registry.execute(
                "study_plan_tool",
                {"user_id": user.id, "db": db, "action": "create", "subjects": []},
            )
        except Exception as exc:  # noqa: BLE001
            raised = exc
    checks.raises("raises_validation_error", raised, AgentValidationError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")


@scenario(
    id="progress_db_empty_user",
    name="Progress tool reports no data for a new student",
    category=Category.TOOLS,
    description="A student with no records must receive insufficient_data=True.",
    expected="data_points=0 and insufficient_data=True",
)
async def progress_db_empty_user(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        result = await ctx.tool_registry.execute(
            "progress_db", {"user_id": user.id, "db": db, "action": "collect"}
        )
    checks = Checks()
    checks.equals("data_points_zero", result.get("data_points"), 0)
    checks.check("insufficient_data", result.get("insufficient_data") is True, str(result.get("insufficient_data")))
    return ctx.result(checks, actual=f"data_points={result.get('data_points')}")


@scenario(
    id="file_manager_lists_own_documents",
    name="File manager lists only the student's documents",
    category=Category.TOOLS,
    description="The file manager must list the authenticated student's documents.",
    expected="one document returned for the owning student",
)
async def file_manager_lists_own_documents(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        await ctx.create_document(db, user.id, "A short study document about cells.", filename="cells.txt")
        result = await ctx.tool_registry.execute(
            "file_manager", {"user_id": user.id, "db": db, "action": "list"}
        )
    checks = Checks()
    checks.equals("one_document", result.get("total"), 1)
    checks.equals("filename", result.get("documents", [{}])[0].get("filename"), "cells.txt")
    return ctx.result(checks, actual=f"total={result.get('total')}")
