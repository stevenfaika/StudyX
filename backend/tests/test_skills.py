"""Step 5 tests — the six custom AI agent skills.

Every test uses the in-memory SQLite fixture, so persistence and student
isolation are exercised against real SQLAlchemy rows. No paid API key is used:
the tests either use MockProvider (deterministic fallback) or a scripted local
provider that returns canned structured output.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.agent.context import SkillContext
from app.agent.exceptions import (
    AgentValidationError,
    LLMProviderError,
    SkillUnavailableError,
)
from app.agent.intent_classifier import Intents
from app.agent.orchestrator import AgentOrchestrator
from app.agent.prompt_manager import PromptManager
from app.agent.providers.base import LLMProvider, LLMResponse
from app.agent.providers.mock_provider import MockProvider
from app.agent.skills import build_default_skill_registry
from app.agent.skills.ai_notes import AINotesSkill
from app.agent.skills.flashcards import FlashcardSkill
from app.agent.skills.homework_helper import HomeworkHelperSkill
from app.agent.skills.progress_analysis import ProgressAnalysisSkill
from app.agent.skills.study_planner import StudyPlannerSkill
from app.agent.skills.test_prep import TestPrepSkill
from app.agent.tool_registry import ToolRegistry
from app.core.security import hash_password
from app.models import (
    AgentExecutionLog,
    Flashcard,
    FlashcardSet,
    HomeworkSession,
    Note,
    Quiz,
    QuizAttempt,
    StudyTask,
)
from app.repositories.document_repository import DocumentRepository
from app.repositories.resource_repositories import (
    PlannerRepository,
    ProgressRepository,
    QuizRepository,
)
from app.repositories.user_repository import UserRepository

SOURCE = (
    "Photosynthesis is the process by which green plants convert light energy into "
    "chemical energy. Chlorophyll absorbs light in the visible spectrum. The light "
    "reactions produce ATP and NADPH inside the thylakoid membrane. The Calvin cycle "
    "uses ATP and NADPH to fix carbon dioxide into glucose. Cellular respiration then "
    "releases energy from glucose inside the mitochondria."
)


# ---------------------------------------------------------------------------
# Test doubles + helpers
# ---------------------------------------------------------------------------
class ScriptedProvider(LLMProvider):
    """Local deterministic provider returning structured test output."""

    name = "scripted"

    async def generate(self, *, prompt, system=None, temperature=0.2, max_tokens=None):
        if '"front"' in prompt and '"back"' in prompt:
            text = (
                '[{"front": "What is photosynthesis?", '
                '"back": "The process that converts light energy into chemical energy."},'
                '{"front": "What does chlorophyll do?", '
                '"back": "It absorbs light in the visible spectrum."},'
                '{"front": "Where does the Calvin cycle fix carbon?", '
                '"back": "It fixes carbon dioxide into glucose."}]'
            )
        elif '"correct_answer"' in prompt and '"type"' in prompt:
            text = (
                '[{"type": "multiple_choice", "prompt": "Which pigment absorbs light?", '
                '"options": ["Chlorophyll", "Glucose", "ATP", "NADPH"], '
                '"correct_answer": "0", "explanation": "Chlorophyll absorbs light.", '
                '"topic": "Photosynthesis"},'
                '{"type": "true_false", "prompt": "The Calvin cycle fixes carbon dioxide.", '
                '"options": [], "correct_answer": "true", '
                '"explanation": "The Calvin cycle fixes carbon dioxide into glucose.", '
                '"topic": "Calvin cycle"},'
                '{"type": "short_answer", "prompt": "Where does cellular respiration occur?", '
                '"correct_answer": "Cellular respiration releases energy from glucose inside the mitochondria.", '
                '"explanation": "Respiration happens in the mitochondria.", '
                '"topic": "Respiration"}]'
            )
        else:
            text = (
                "Step 1: Restate the problem.\n"
                "Step 2: Identify the given values and the unknown.\n"
                "Step 3: Apply the relevant rule and compute the result.\n"
                "Assumption: the domain is the real numbers.\n"
                "I am not certain until you check the arithmetic yourself."
            )
        return LLMResponse(text=text, provider=self.name, model="scripted", latency_ms=1)


class FailingProvider(LLMProvider):
    name = "failing"

    async def generate(self, *, prompt, system=None, temperature=0.2, max_tokens=None):
        raise LLMProviderError("simulated provider outage")


async def _create_user(db, label: str = "student"):
    return await UserRepository(db).create(
        email=f"{label}_{uuid.uuid4().hex[:8]}@example.com",
        hashed_password=hash_password("pw123456"),
        display_name=label,
    )


def _context(db, user_id, message, intent, provider, options=None) -> SkillContext:
    return SkillContext(
        user_id=user_id,
        message=message,
        intent=intent,
        request_id=uuid.uuid4().hex,
        memory=[],
        tools=ToolRegistry(),
        prompts=PromptManager(),
        llm=provider,
        options=options or {},
        db=db,
    )


# ---------------------------------------------------------------------------
# 1. Registration and routing
# ---------------------------------------------------------------------------
def test_all_six_skills_registered():
    registry = build_default_skill_registry()
    names = {info.name for info in registry.list_skills()}
    assert {
        "homework_helper",
        "ai_notes",
        "flashcards",
        "test_prep",
        "study_planner",
        "progress_analysis",
        "general_question",
    } <= names
    assert len(registry) == 7


@pytest.mark.parametrize(
    "intent,expected_skill",
    [
        (Intents.HOMEWORK_HELP, "homework_helper"),
        (Intents.GENERATE_NOTES, "ai_notes"),
        (Intents.GENERATE_FLASHCARDS, "flashcards"),
        (Intents.TEST_PREPARATION, "test_prep"),
        (Intents.CREATE_STUDY_PLAN, "study_planner"),
        (Intents.ANALYZE_PROGRESS, "progress_analysis"),
        (Intents.TUTOR_QUESTION, "general_question"),
    ],
)
def test_intent_routing(intent, expected_skill):
    registry = build_default_skill_registry()
    skill = registry.find_by_intent(intent)
    assert skill is not None
    assert skill.name == expected_skill


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,expected_skill",
    [
        ("help me solve this equation step by step", "homework_helper"),
        ("generate notes for chapter 3", "ai_notes"),
        ("make flashcards for biology", "flashcards"),
        ("quiz me on biology", "test_prep"),
        ("create a study plan for my finals", "study_planner"),
        ("how am i doing in biology", "progress_analysis"),
    ],
)
async def test_orchestrator_routes_each_intent(db_session, message, expected_skill):
    user = await _create_user(db_session)
    orchestrator = AgentOrchestrator(
        provider=MockProvider(),
        skill_registry=build_default_skill_registry(),
        tool_registry=ToolRegistry(),
    )
    result = await orchestrator.handle(db=db_session, user_id=user.id, message=message)
    assert result.selected_skill == expected_skill


# ---------------------------------------------------------------------------
# 2. HomeworkHelperSkill
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_homework_skill_explains_with_test_provider(db_session):
    user = await _create_user(db_session)
    skill = HomeworkHelperSkill()
    context = _context(
        db_session, user.id, "solve the derivative of x^2 step by step", Intents.HOMEWORK_HELP,
        ScriptedProvider(),
    )

    result = await skill.execute(context)

    assert "Step 1" in result.text
    assert result.metadata["subject"] == "Mathematics"
    assert result.metadata["fallback"] is False
    sessions = (await db_session.execute(
        select(HomeworkSession).where(HomeworkSession.user_id == user.id)
    )).scalars().all()
    assert len(sessions) == 1
    assert sessions[0].subject == "Mathematics"


@pytest.mark.asyncio
async def test_homework_skill_mock_is_labelled_and_not_fabricated(db_session):
    user = await _create_user(db_session)
    result = await HomeworkHelperSkill().execute(
        _context(db_session, user.id, "solve the integral of x dx", Intents.HOMEWORK_HELP, MockProvider())
    )

    lowered = result.text.lower()
    assert "no real ai model was used" in lowered
    assert "did **not** generate" in lowered
    assert result.metadata["fallback"] is True
    assert any("MockProvider" in warning for warning in result.warnings)


def test_homework_skill_rejects_empty_input():
    skill = HomeworkHelperSkill()
    with pytest.raises(AgentValidationError):
        skill.validate_input("   ")
    with pytest.raises(AgentValidationError):
        skill.validate_input("hi")


@pytest.mark.parametrize(
    "skill",
    [
        HomeworkHelperSkill(),
        AINotesSkill(),
        FlashcardSkill(),
        TestPrepSkill(),
        StudyPlannerSkill(),
        ProgressAnalysisSkill(),
    ],
    ids=[
        "homework_helper",
        "ai_notes",
        "flashcards",
        "test_prep",
        "study_planner",
        "progress_analysis",
    ],
)
def test_every_skill_rejects_empty_input(skill):
    with pytest.raises(AgentValidationError):
        skill.validate_input("   ")


# ---------------------------------------------------------------------------
# 3. AINotesSkill
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_notes_skill_generates_and_persists(db_session):
    user = await _create_user(db_session)
    result = await AINotesSkill().execute(
        _context(
            db_session, user.id, "generate notes for this passage", Intents.GENERATE_NOTES,
            ScriptedProvider(), options={"source_text": SOURCE, "title": "Photosynthesis"},
        )
    )

    assert "Saved as note" in result.text
    notes = (await db_session.execute(select(Note).where(Note.user_id == user.id))).scalars().all()
    assert len(notes) == 1
    assert notes[0].title == "Photosynthesis"
    assert result.metadata["note_id"] == notes[0].id
    assert result.requires_sources is True
    assert result.source_refs


@pytest.mark.asyncio
async def test_notes_skill_mock_fallback_quotes_source(db_session):
    user = await _create_user(db_session)
    result = await AINotesSkill().execute(
        _context(
            db_session, user.id, "make notes", Intents.GENERATE_NOTES,
            MockProvider(), options={"source_text": SOURCE},
        )
    )

    assert "Fallback mode" in result.text
    assert "Photosynthesis is the process" in result.text
    assert result.metadata["fallback"] is True
    notes = (await db_session.execute(select(Note).where(Note.user_id == user.id))).scalars().all()
    assert len(notes) == 1


@pytest.mark.asyncio
async def test_notes_skill_rejects_insufficient_material(db_session):
    user = await _create_user(db_session)
    with pytest.raises(SkillUnavailableError):
        await AINotesSkill().execute(
            _context(db_session, user.id, "make notes", Intents.GENERATE_NOTES, MockProvider())
        )


@pytest.mark.asyncio
async def test_notes_skill_enforces_document_ownership(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    doc = await DocumentRepository(db_session).create(
        user_id=owner.id,
        filename="lecture.txt",
        stored_path="/tmp/lecture.txt",
        file_size_bytes=10,
        mime_type="text/plain",
        course_tag="Biology",
    )
    await DocumentRepository(db_session).add_chunk(
        document_id=doc.id, user_id=owner.id, chunk_index=0, content=SOURCE
    )

    with pytest.raises(AgentValidationError):
        await AINotesSkill().execute(
            _context(
                db_session, other.id, "make notes", Intents.GENERATE_NOTES,
                MockProvider(), options={"document_id": doc.id},
            )
        )


# ---------------------------------------------------------------------------
# 4. FlashcardSkill
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_flashcard_skill_creates_and_saves_cards(db_session):
    user = await _create_user(db_session)
    result = await FlashcardSkill().execute(
        _context(
            db_session, user.id, "make 2 flashcards on biology", Intents.GENERATE_FLASHCARDS,
            ScriptedProvider(), options={"source_text": SOURCE, "count": 2, "difficulty": "easy"},
        )
    )

    assert result.metadata["card_count"] == 2
    assert result.metadata["difficulty"] == "easy"
    sets = (await db_session.execute(
        select(FlashcardSet).where(FlashcardSet.user_id == user.id)
    )).scalars().all()
    assert len(sets) == 1
    cards = (await db_session.execute(
        select(Flashcard).where(Flashcard.user_id == user.id)
    )).scalars().all()
    assert len(cards) == 2
    assert all(card.flashcard_set_id == sets[0].id for card in cards)
    assert all(card.card_type == "QA" for card in cards)


@pytest.mark.asyncio
async def test_flashcard_retrieval_and_review_are_user_scoped(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    skill = FlashcardSkill()
    await skill.execute(
        _context(
            db_session, owner.id, "make flashcards", Intents.GENERATE_FLASHCARDS,
            ScriptedProvider(), options={"source_text": SOURCE, "count": 1},
        )
    )
    card = (await db_session.execute(
        select(Flashcard).where(Flashcard.user_id == owner.id)
    )).scalars().first()

    owner_list = await skill.execute(
        _context(db_session, owner.id, "list my flashcards", Intents.GENERATE_FLASHCARDS,
                 MockProvider(), options={"action": "list"})
    )
    other_list = await skill.execute(
        _context(db_session, other.id, "list my flashcards", Intents.GENERATE_FLASHCARDS,
                 MockProvider(), options={"action": "list"})
    )
    assert f"Set #{card.flashcard_set_id}" in owner_list.text
    assert "no flashcard sets" in other_list.text.lower()

    with pytest.raises(AgentValidationError):
        await skill.execute(
            _context(db_session, other.id, "review", Intents.GENERATE_FLASHCARDS,
                     MockProvider(), options={"action": "review", "card_id": card.id})
        )

    reviewed = await skill.execute(
        _context(db_session, owner.id, "review", Intents.GENERATE_FLASHCARDS,
                 MockProvider(), options={"action": "review", "card_id": card.id, "remembered": True})
    )
    assert reviewed.metadata["box"] == 2


@pytest.mark.asyncio
async def test_flashcard_skill_mock_requires_material(db_session):
    user = await _create_user(db_session)
    with pytest.raises(SkillUnavailableError):
        await FlashcardSkill().execute(
            _context(db_session, user.id, "make flashcards for biology",
                     Intents.GENERATE_FLASHCARDS, MockProvider())
        )


# ---------------------------------------------------------------------------
# 5. TestPrepSkill
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_test_prep_generates_quiz_and_grades_answers(db_session):
    user = await _create_user(db_session)
    skill = TestPrepSkill()
    generated = await skill.execute(
        _context(
            db_session, user.id, "quiz me on biology", Intents.TEST_PREPARATION,
            ScriptedProvider(), options={"source_text": SOURCE, "count": 3, "difficulty": "medium"},
        )
    )

    quiz_id = generated.metadata["quiz_id"]
    assert generated.metadata["question_count"] == 3
    questions = (await db_session.execute(
        select(Quiz).where(Quiz.id == quiz_id)
    )).scalars().first()
    assert questions is not None and questions.user_id == user.id

    submitted = await skill.execute(
        _context(
            db_session, user.id, "submit my quiz answers", Intents.TEST_PREPARATION,
            MockProvider(),
            options={
                "action": "submit",
                "quiz_id": quiz_id,
                "answers": {
                    "0": "A",
                    "1": "true",
                    "2": "Cellular respiration releases energy from glucose inside the mitochondria.",
                },
            },
        )
    )

    assert submitted.metadata["score_percentage"] == 100.0
    assert submitted.metadata["correct_count"] == 3
    assert submitted.metadata["weak_topics"] == []
    attempts = (await db_session.execute(
        select(QuizAttempt).where(QuizAttempt.user_id == user.id)
    )).scalars().all()
    assert len(attempts) == 1
    assert attempts[0].score_percentage == 100.0


@pytest.mark.asyncio
async def test_test_prep_wrong_answers_report_weak_topics(db_session):
    user = await _create_user(db_session)
    skill = TestPrepSkill()
    generated = await skill.execute(
        _context(
            db_session, user.id, "quiz me", Intents.TEST_PREPARATION,
            ScriptedProvider(), options={"source_text": SOURCE, "count": 3},
        )
    )
    submitted = await skill.execute(
        _context(
            db_session, user.id, "grade my answers", Intents.TEST_PREPARATION,
            MockProvider(),
            options={
                "action": "submit",
                "quiz_id": generated.metadata["quiz_id"],
                "answers": {"0": "B", "1": "false", "2": "no idea"},
            },
        )
    )
    assert submitted.metadata["score_percentage"] == 0.0
    assert set(submitted.metadata["weak_topics"]) == {
        "Photosynthesis", "Calvin cycle", "Respiration"
    }


@pytest.mark.asyncio
async def test_test_prep_blocks_cross_user_submission(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    skill = TestPrepSkill()
    generated = await skill.execute(
        _context(
            db_session, owner.id, "quiz me", Intents.TEST_PREPARATION,
            ScriptedProvider(), options={"source_text": SOURCE, "count": 3},
        )
    )
    with pytest.raises(AgentValidationError):
        await skill.execute(
            _context(
                db_session, other.id, "submit", Intents.TEST_PREPARATION, MockProvider(),
                options={"action": "submit", "quiz_id": generated.metadata["quiz_id"],
                         "answers": {"0": "A"}},
            )
        )


# ---------------------------------------------------------------------------
# 6. StudyPlannerSkill
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_study_planner_respects_daily_budget(db_session):
    user = await _create_user(db_session)
    deadline = (date.today() + timedelta(days=6)).isoformat()
    result = await StudyPlannerSkill().execute(
        _context(
            db_session, user.id, "build my study plan", Intents.CREATE_STUDY_PLAN,
            MockProvider(),
            options={
                "subjects": ["Mathematics", "Biology"],
                "deadline": deadline,
                "daily_hours": 2,
                "difficulty": 4,
            },
        )
    )

    plans = (await db_session.execute(
        select(StudyTask).where(StudyTask.user_id == user.id)
    )).scalars().all()
    assert plans, "expected scheduled tasks"
    by_day: dict[date, int] = {}
    for task in plans:
        by_day[task.task_date] = by_day.get(task.task_date, 0) + task.duration_minutes
    assert all(minutes <= 120 for minutes in by_day.values())
    assert len(result.metadata["plans"]) == 2
    assert result.metadata["daily_minutes"] == 120
    assert result.metadata["deadline_assumed"] is False


@pytest.mark.asyncio
async def test_study_planner_marks_task_complete(db_session):
    user = await _create_user(db_session)
    skill = StudyPlannerSkill()
    await skill.execute(
        _context(
            db_session, user.id, "create a study plan", Intents.CREATE_STUDY_PLAN,
            MockProvider(),
            options={"subjects": ["Biology"], "deadline": 5, "daily_hours": 1},
        )
    )
    task = (await db_session.execute(
        select(StudyTask).where(StudyTask.user_id == user.id)
    )).scalars().first()

    result = await skill.execute(
        _context(
            db_session, user.id, "mark task done", Intents.CREATE_STUDY_PLAN,
            MockProvider(), options={"action": "complete_task", "task_id": task.id},
        )
    )
    assert result.metadata["status"] == "completed"
    refreshed = (await db_session.execute(
        select(StudyTask).where(StudyTask.id == task.id)
    )).scalars().first()
    assert refreshed.status == "completed"
    assert refreshed.completed_at is not None


@pytest.mark.asyncio
async def test_study_planner_labels_assumptions(db_session):
    user = await _create_user(db_session)
    result = await StudyPlannerSkill().execute(
        _context(db_session, user.id, "create a study plan", Intents.CREATE_STUDY_PLAN, MockProvider())
    )
    assert result.metadata["deadline_assumed"] is True
    assert result.metadata["hours_assumed"] is True
    assert any("assumed a 7-day horizon" in warning for warning in result.warnings)
    assert result.metadata["plans"][0]["course"] == "General Study"


# ---------------------------------------------------------------------------
# 7. ProgressAnalysisSkill
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_progress_analysis_reports_insufficient_data(db_session):
    user = await _create_user(db_session)
    result = await ProgressAnalysisSkill().execute(
        _context(db_session, user.id, "how am i doing", Intents.ANALYZE_PROGRESS, MockProvider())
    )
    assert result.metadata["insufficient_data"] is True
    assert "Not enough data" in result.text
    assert result.metadata["data_points"] == 0


@pytest.mark.asyncio
async def test_progress_analysis_uses_real_records_only(db_session):
    user = await _create_user(db_session)

    progress_repo = ProgressRepository(db_session)
    biology = await progress_repo.get_or_create(user_id=user.id, topic="Biology")
    biology.mastery_score = 85.0
    biology.total_quizzes_taken = 2
    biology.total_flashcard_reviews = 4
    calculus = await progress_repo.get_or_create(user_id=user.id, topic="Calculus")
    calculus.mastery_score = 35.0

    quiz_repo = QuizRepository(db_session)
    quiz = await quiz_repo.create_quiz(
        user_id=user.id, title="Seed quiz", difficulty="medium", question_count=2
    )
    await quiz_repo.record_attempt(
        user_id=user.id, quiz_id=quiz.id, score_percentage=50.0, answers_json="{}"
    )

    planner = PlannerRepository(db_session)
    plan = await planner.upsert_plan(
        user_id=user.id, exam_date=date.today() + timedelta(days=5),
        course_name="Biology", difficulty=3,
    )
    await planner.add_task(
        user_id=user.id, study_plan_id=plan.id, task_date=date.today(),
        task_type="review_notes", title="Review", duration_minutes=30,
    )
    done = await planner.add_task(
        user_id=user.id, study_plan_id=plan.id, task_date=date.today(),
        task_type="take_quiz", title="Quiz", duration_minutes=30,
    )
    await planner.update_task_status(done, "completed")

    result = await ProgressAnalysisSkill().execute(
        _context(db_session, user.id, "analyze my progress", Intents.ANALYZE_PROGRESS, MockProvider())
    )

    metrics = result.metadata["metrics"]
    assert metrics["average_mastery"] == 60.0
    assert metrics["average_quiz_score"] == 50.0
    assert metrics["task_completion_rate"] == 50.0
    assert metrics["composite_indicator"] == 55.0
    assert metrics["flashcard_reviews"] == 4
    assert result.metadata["strong_topics"] == ["Biology"]
    assert result.metadata["weak_topics"] == ["Calculus"]
    assert "85.0" in result.text and "35.0" in result.text


@pytest.mark.asyncio
async def test_progress_analysis_is_isolated_per_student(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    progress_repo = ProgressRepository(db_session)
    row = await progress_repo.get_or_create(user_id=owner.id, topic="Biology")
    row.mastery_score = 90.0

    result = await ProgressAnalysisSkill().execute(
        _context(db_session, other.id, "analyze my progress", Intents.ANALYZE_PROGRESS, MockProvider())
    )
    assert result.metadata["insufficient_data"] is True


# ---------------------------------------------------------------------------
# 8. Provider failures + structured output
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_provider_failure_is_logged_and_raised(db_session):
    user = await _create_user(db_session)
    orchestrator = AgentOrchestrator(
        provider=FailingProvider(),
        skill_registry=build_default_skill_registry(),
        tool_registry=ToolRegistry(),
    )
    with pytest.raises(LLMProviderError):
        await orchestrator.handle(
            db=db_session, user_id=user.id, message="solve this integral step by step"
        )

    logs = (await db_session.execute(
        select(AgentExecutionLog).where(AgentExecutionLog.user_id == user.id)
    )).scalars().all()
    assert len(logs) == 1
    assert logs[0].status == "error"
    assert "simulated provider outage" in (logs[0].error_message or "")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "skill,message,intent,options",
    [
        (HomeworkHelperSkill(), "solve x + 1 = 2", Intents.HOMEWORK_HELP, None),
        (AINotesSkill(), "generate notes", Intents.GENERATE_NOTES, {"source_text": SOURCE}),
        (FlashcardSkill(), "make flashcards", Intents.GENERATE_FLASHCARDS, {"source_text": SOURCE}),
        (TestPrepSkill(), "quiz me", Intents.TEST_PREPARATION, {"source_text": SOURCE}),
    ],
    ids=["homework_helper", "ai_notes", "flashcards", "test_prep"],
)
async def test_provider_failure_propagates_from_llm_skills(
    db_session, skill, message, intent, options
):
    user = await _create_user(db_session)
    with pytest.raises(LLMProviderError):
        await skill.execute(
            _context(db_session, user.id, message, intent, FailingProvider(), options=options)
        )


@pytest.mark.asyncio
async def test_structured_skill_outputs_are_validated(db_session):
    user = await _create_user(db_session)
    skill = FlashcardSkill()
    result = await skill.execute(
        _context(
            db_session, user.id, "make flashcards", Intents.GENERATE_FLASHCARDS,
            ScriptedProvider(), options={"source_text": SOURCE, "count": 2},
        )
    )
    assert isinstance(result.metadata["flashcard_set_id"], int)
    assert result.metadata["card_count"] == 2
    assert result.text.strip()
    assert result.warnings == []


# ---------------------------------------------------------------------------
# 9. API integration with skill options
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_agent_chat_endpoint_accepts_skill_options(client: AsyncClient, auth_headers):
    response = await client.post(
        "/api/v1/agent/chat",
        headers=auth_headers,
        json={
            "message": "generate notes for the passage",
            "options": {"source_text": SOURCE, "title": "API Notes"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["selected_skill"] == "ai_notes"
    assert "Saved as note" in body["response"]


@pytest.mark.asyncio
async def test_agent_skills_endpoint_lists_six_skills(client: AsyncClient):
    response = await client.get("/api/v1/agent/skills")
    assert response.status_code == 200
    names = {item["name"] for item in response.json()}
    assert {"homework_helper", "ai_notes", "flashcards", "test_prep",
            "study_planner", "progress_analysis"} <= names
