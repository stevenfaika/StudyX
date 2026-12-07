"""Memory + personalization scenarios — real MemoryService and MemoryManager."""
from __future__ import annotations

from app.agent.context import MemoryManager
from app.agent.memory.schemas import MemoryCreateRequest, MemoryUpdateRequest
from app.agent.memory.service import MemoryService
from app.harness.assertions import Checks
from app.harness.models import Category
from app.harness.scenario_registry import scenario
from app.utils.errors import AppError


@scenario(
    id="memory_save_and_retrieve",
    name="Saved preference is retrieved for a relevant request",
    category=Category.MEMORY,
    description="A saved learning preference must be recalled for a related request.",
    expected="recall returns the saved preference",
)
async def memory_save_and_retrieve(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        service = MemoryService(db, user.id)
        await service.create(
            MemoryCreateRequest(
                memory_type="learning_preference",
                content="Prefers step-by-step explanations with worked examples",
                subject="Study habits",
                importance=4,
            )
        )
        recalled = await MemoryManager(db, user.id).recall(
            "Explain recursion step by step", limit=5
        )
    checks = Checks()
    checks.at_least("memories_recalled", len(recalled), 1)
    checks.contains("preference_present", " ".join(item.content for item in recalled), "step-by-step")
    return ctx.result(checks, actual=f"recalled={len(recalled)}")


@scenario(
    id="memory_update",
    name="Saved memory can be updated",
    category=Category.MEMORY,
    description="Updating a memory must persist the new content for the owner.",
    expected="updated content is returned and listed",
)
async def memory_update(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        service = MemoryService(db, user.id)
        created = await service.create(
            MemoryCreateRequest(memory_type="profile", content="Prefers long explanations")
        )
        updated = await service.update(
            created.id, MemoryUpdateRequest(content="Prefers concise bullet notes")
        )
        listing = await service.list(page=1, page_size=10)
    checks = Checks()
    checks.equals("content_updated", updated.content, "Prefers concise bullet notes")
    checks.check(
        "listed_content_updated",
        any(item.content == "Prefers concise bullet notes" for item in listing.items),
        "listing did not contain the updated content",
    )
    return ctx.result(checks, actual=updated.content)


@scenario(
    id="memory_delete",
    name="Saved memory can be deleted",
    category=Category.MEMORY,
    description="Deleting an owned memory must remove it permanently.",
    expected="a later fetch raises a not-found error",
)
async def memory_delete(ctx):
    checks = Checks()
    raised: Exception | None = None
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        service = MemoryService(db, user.id)
        created = await service.create(
            MemoryCreateRequest(memory_type="interaction", content="Studied the water cycle")
        )
        await service.delete(created.id)
        try:
            await service.update(created.id, MemoryUpdateRequest(content="should fail"))
        except Exception as exc:  # noqa: BLE001
            raised = exc
    checks.raises("deleted_memory_missing", raised, AppError)
    return ctx.result(checks, actual=type(raised).__name__ if raised else "no exception")


@scenario(
    id="memory_personalization_disabled",
    name="Disabled personalization removes memory context",
    category=Category.MEMORY,
    description="When personalization is off, recall must return no memories.",
    expected="settings report disabled and recall returns []",
)
async def memory_personalization_disabled(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        service = MemoryService(db, user.id)
        await service.create(
            MemoryCreateRequest(
                memory_type="learning_preference",
                content="Prefers step-by-step explanations",
            )
        )
        settings = await service.update_settings(False)
        recalled = await MemoryManager(db, user.id).recall("Explain recursion step by step")
    checks = Checks()
    checks.check("personalization_off", settings.personalization_enabled is False, "still enabled")
    checks.equals("no_memories_recalled", recalled, [])
    return ctx.result(checks, actual=f"enabled={settings.personalization_enabled}, recalled={len(recalled)}")


@scenario(
    id="memory_user_isolation",
    name="Memories are isolated between students",
    category=Category.MEMORY,
    description="Student B must never see or modify student A's memories.",
    expected="B recalls nothing from A and cannot delete A's memory",
)
async def memory_user_isolation(ctx):
    checks = Checks()
    raised: Exception | None = None
    async with ctx.session() as db:
        student_a = await ctx.create_user(db, email="harness_isolation_a@example.test")
        student_b = await ctx.create_user(db, email="harness_isolation_b@example.test")
        service_a = MemoryService(db, student_a.id)
        created = await service_a.create(
            MemoryCreateRequest(
                memory_type="academic_context",
                content="Private note: preparing for a calculus final",
                subject="Calculus",
            )
        )

        service_b = MemoryService(db, student_b.id)
        listing_b = await service_b.list(page=1, page_size=50)
        recalled_b = await MemoryManager(db, student_b.id).recall("calculus final", limit=5)
        try:
            await service_b.delete(created.id)
        except Exception as exc:  # noqa: BLE001
            raised = exc

    checks.check("b_list_empty", listing_b.meta.total == 0, f"total={listing_b.meta.total}")
    checks.equals("b_recall_empty", recalled_b, [])
    checks.raises("b_cannot_delete_a", raised, AppError)
    return ctx.result(checks, actual=f"b_total={listing_b.meta.total}")


@scenario(
    id="memory_clear",
    name="A student can clear their own memories",
    category=Category.MEMORY,
    description="Clearing removes only the authenticated student's memories.",
    expected="two memories deleted and the count drops to zero",
)
async def memory_clear(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        service = MemoryService(db, user.id)
        await service.create(MemoryCreateRequest(memory_type="profile", content="First memory"))
        await service.create(MemoryCreateRequest(memory_type="profile", content="Second memory"))
        deleted = await service.clear()
        listing = await service.list(page=1, page_size=10)
    checks = Checks()
    checks.equals("deleted_count", deleted, 2)
    checks.equals("no_memories_left", listing.meta.total, 0)
    return ctx.result(checks, actual=f"deleted={deleted}, remaining={listing.meta.total}")


@scenario(
    id="memory_relevance_ranking",
    name="Relevant memories outrank unrelated ones",
    category=Category.MEMORY,
    description="Retrieval must rank a matching topic above an unrelated memory.",
    expected="the calculus memory is recalled first",
)
async def memory_relevance_ranking(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
        service = MemoryService(db, user.id)
        await service.create(
            MemoryCreateRequest(
                memory_type="academic_context",
                content="Currently studying calculus derivatives and limits",
                subject="Calculus",
            )
        )
        await service.create(
            MemoryCreateRequest(
                memory_type="academic_context",
                content="Preparing a history presentation about the industrial revolution",
                subject="History",
            )
        )
        recalled = await MemoryManager(db, user.id).recall(
            "Help with calculus derivative limits practice", limit=3
        )
    checks = Checks()
    checks.at_least("something_recalled", len(recalled), 1)
    checks.contains(
        "calculus_first",
        recalled[0].content if recalled else "",
        "calculus",
    )
    return ctx.result(checks, actual=recalled[0].content[:60] if recalled else "none")
