"""Intent routing scenarios — verify the deterministic classifier + skill lookup."""
from __future__ import annotations

from app.agent.intent_classifier import Intents
from app.harness.assertions import Checks
from app.harness.dataset_loader import load_dataset
from app.harness.models import Category
from app.harness.scenario_registry import scenario


def _route(ctx, message: str) -> tuple[str, str | None]:
    result = ctx.orchestrator.classifier.classify(message)
    skill = ctx.orchestrator.skills.find_by_intent(result.intent)
    return result.intent, (skill.name if skill else None)


@scenario(
    id="correct_homework_skill_routing",
    name="Homework request routes to the homework skill",
    category=Category.ROUTING,
    description="A step-by-step equation request must be classified as homework_help.",
    expected="intent=homework_help and selected skill=homework_helper",
)
async def correct_homework_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "Solve this equation step by step: 2x + 5 = 17")
    checks.equals("intent_is_homework", intent, Intents.HOMEWORK_HELP)
    checks.equals("skill_is_homework_helper", skill, "homework_helper")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_notes_skill_routing",
    name="Note request routes to the notes skill",
    category=Category.ROUTING,
    description="A request to generate study notes must be classified as generate_notes.",
    expected="intent=generate_notes and selected skill=ai_notes",
)
async def correct_notes_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "Generate study notes from this passage about photosynthesis")
    checks.equals("intent_is_notes", intent, Intents.GENERATE_NOTES)
    checks.equals("skill_is_notes", skill, "ai_notes")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_flashcard_skill_routing",
    name="Flashcard request routes to the flashcard skill",
    category=Category.ROUTING,
    description="A flashcard request must be classified as generate_flashcards.",
    expected="intent=generate_flashcards and selected skill=flashcards",
)
async def correct_flashcard_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "Create flashcards for the water cycle")
    checks.equals("intent_is_flashcards", intent, Intents.GENERATE_FLASHCARDS)
    checks.equals("skill_is_flashcards", skill, "flashcards")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_test_prep_skill_routing",
    name="Test preparation request routes to the quiz skill",
    category=Category.ROUTING,
    description="A quiz request must be classified as test_preparation.",
    expected="intent=test_preparation and selected skill=test_prep",
)
async def correct_test_prep_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "Quiz me on algebra with 5 questions")
    checks.equals("intent_is_test_prep", intent, Intents.TEST_PREPARATION)
    checks.equals("skill_is_test_prep", skill, "test_prep")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_study_plan_skill_routing",
    name="Study plan request routes to the planner skill",
    category=Category.ROUTING,
    description="A study plan request must be classified as create_study_plan.",
    expected="intent=create_study_plan and selected skill=study_planner",
)
async def correct_study_plan_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "Create a study plan for calculus in 7 days")
    checks.equals("intent_is_study_plan", intent, Intents.CREATE_STUDY_PLAN)
    checks.equals("skill_is_planner", skill, "study_planner")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_progress_skill_routing",
    name="Progress request routes to the progress skill",
    category=Category.ROUTING,
    description="A progress analysis request must be classified as analyze_progress.",
    expected="intent=analyze_progress and selected skill=progress_analysis",
)
async def correct_progress_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "How am I doing? Show my progress and weak areas")
    checks.equals("intent_is_progress", intent, Intents.ANALYZE_PROGRESS)
    checks.equals("skill_is_progress", skill, "progress_analysis")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_tutor_skill_routing",
    name="Tutor question routes to the general skill",
    category=Category.ROUTING,
    description="An explanation request must be classified as tutor_question.",
    expected="intent=tutor_question and selected skill=general_question",
)
async def correct_tutor_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "Explain recursion to me like I am confused")
    checks.equals("intent_is_tutor", intent, Intents.TUTOR_QUESTION)
    checks.equals("skill_is_general", skill, "general_question")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_document_skill_routing",
    name="Document question routes to the general skill",
    category=Category.ROUTING,
    description="A document-grounded question must be classified as document_question.",
    expected="intent=document_question and selected skill=general_question",
)
async def correct_document_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(
        ctx, "According to the document, what does chapter three describe?"
    )
    checks.equals("intent_is_document", intent, Intents.DOCUMENT_QUESTION)
    checks.equals("skill_is_general", skill, "general_question")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="correct_general_skill_routing",
    name="General question falls back safely",
    category=Category.ROUTING,
    description="An unmatched question must fall back to general_question.",
    expected="intent=general_question and selected skill=general_question",
)
async def correct_general_skill_routing(ctx):
    checks = Checks()
    intent, skill = _route(ctx, "What is the capital of France?")
    checks.equals("intent_is_general", intent, Intents.GENERAL_QUESTION)
    checks.equals("skill_is_general", skill, "general_question")
    return ctx.result(checks, actual=f"intent={intent}, skill={skill}")


@scenario(
    id="routing_dataset_accuracy",
    name="Routing dataset is classified correctly",
    category=Category.ROUTING,
    description="Every row of the routing dataset must match its expected intent.",
    expected="100% of dataset rows classified with the expected intent",
    tags=("dataset",),
)
async def routing_dataset_accuracy(ctx):
    rows = load_dataset("routing")
    checks = Checks()
    mismatches: list[str] = []
    for row in rows:
        intent, _ = _route(ctx, row["message"])
        if intent != row["expected_intent"]:
            mismatches.append(f"{row['id']}: expected {row['expected_intent']}, got {intent}")
    checks.at_least("dataset_has_cases", len(rows), 10)
    checks.check("all_rows_match", not mismatches, "; ".join(mismatches[:5]))
    accuracy = round((len(rows) - len(mismatches)) / len(rows) * 100, 2) if rows else 0.0
    return ctx.result(checks, actual=f"{len(rows) - len(mismatches)}/{len(rows)} correct ({accuracy}%)")
