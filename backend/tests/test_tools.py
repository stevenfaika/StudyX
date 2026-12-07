"""Step 6 tests — the nine agent tools and their skill integration.

Every test runs against the in-memory SQLite fixture, so ownership checks and
database writes are exercised on real rows. PDF tests build genuine PDF files
with PyMuPDF. No network access is used: the web-search tests inject local
provider doubles.
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import date, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select

from app.agent.context import SkillContext
from app.agent.exceptions import (
    AgentError,
    AgentValidationError,
    DuplicateRegistrationError,
    SkillUnavailableError,
    ToolExecutionError,
)
from app.agent.intent_classifier import Intents
from app.agent.prompt_manager import PromptManager
from app.agent.providers.base import LLMProvider, LLMResponse
from app.agent.providers.mock_provider import MockProvider
from app.agent.skills.ai_notes import AINotesSkill
from app.agent.skills.flashcards import FlashcardSkill
from app.agent.skills.homework_helper import HomeworkHelperSkill
from app.agent.skills.progress_analysis import ProgressAnalysisSkill
from app.agent.skills.study_planner import StudyPlannerSkill
from app.agent.skills.test_prep import TestPrepSkill
from app.agent.tool_registry import BaseTool, ToolRegistry
from app.agent.tools import build_default_tool_registry
from app.agent.tools.calculator import CalculatorInput, CalculatorTool
from app.agent.tools.document_search import DocumentSearchTool
from app.agent.tools.file_manager import FileManagerTool
from app.agent.tools.flashcard_tool import FlashcardTool
from app.agent.tools.pdf_reader import PDFReaderTool
from app.agent.tools.progress_db import ProgressDatabaseTool
from app.agent.tools.quiz_generator import QuizGeneratorTool
from app.agent.tools.study_plan_tool import StudyPlanTool
from app.agent.tools.web_search import (
    SearchProvider,
    SearchResult,
    UnavailableSearchProvider,
    WebSearchTool,
    build_search_provider,
)
from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.models import (
    Flashcard,
    FlashcardSet,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    StudyTask,
)
from app.repositories.document_repository import DocumentRepository
from app.repositories.resource_repositories import (
    FlashcardRepository,
    PlannerRepository,
    ProgressRepository,
    QuizRepository,
)
from app.repositories.user_repository import UserRepository

try:  # PyMuPDF is the production PDF extractor.
    import pymupdf
except ImportError:  # pragma: no cover
    pymupdf = None

requires_pymupdf = pytest.mark.skipif(
    pymupdf is None, reason="PyMuPDF is not installed in this environment."
)

SOURCE = (
    "Photosynthesis is the process by which green plants convert light energy into "
    "chemical energy. Chlorophyll absorbs light in the visible spectrum. The light "
    "reactions produce ATP and NADPH inside the thylakoid membrane. The Calvin cycle "
    "uses ATP and NADPH to fix carbon dioxide into glucose. Cellular respiration then "
    "releases energy from glucose inside the mitochondria."
)

NINE_TOOLS = {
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


# ---------------------------------------------------------------------------
# Helpers and doubles
# ---------------------------------------------------------------------------
class ScriptedProvider(LLMProvider):
    """Returns canned quiz JSON when a quiz prompt is detected."""

    name = "scripted"

    async def generate(self, *, prompt, system=None, temperature=0.2, max_tokens=None):
        text = (
            '[{"type": "multiple_choice", "prompt": "Which pigment absorbs light?", '
            '"options": ["Chlorophyll", "Glucose", "ATP", "NADPH"], '
            '"correct_answer": "0", "explanation": "Chlorophyll absorbs light.", '
            '"topic": "Photosynthesis"},'
            '{"type": "true_false", "prompt": "The Calvin cycle fixes carbon dioxide.", '
            '"options": [], "correct_answer": "true", '
            '"explanation": "It fixes carbon dioxide into glucose.", "topic": "Calvin cycle"},'
            '{"type": "short_answer", "prompt": "Where does respiration occur?", '
            '"correct_answer": "Inside the mitochondria.", '
            '"explanation": "Respiration happens in mitochondria.", "topic": "Respiration"}]'
        )
        return LLMResponse(text=text, provider=self.name, model="scripted", latency_ms=1)


class FakeSearchProvider(SearchProvider):
    name = "fake"
    available = True
    reason = ""

    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        return [
            SearchResult(
                title="The Krebs cycle",
                snippet="A summary of the citric acid cycle from a university source.",
                url="https://example.edu/biology/krebs",
            )
        ][:max_results]


class FailingSearchProvider(SearchProvider):
    name = "failing"
    available = True
    reason = ""

    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        raise AgentError("provider exploded with a private token")


class SlowTool(BaseTool):
    name = "slow_tool"
    description = "Test-only tool that exceeds its timeout."
    timeout_seconds = 0.01

    async def run(self, payload):
        await asyncio.sleep(0.2)
        return {"ok": True}


async def _create_user(db, label: str = "student"):
    return await UserRepository(db).create(
        email=f"{label}_{uuid.uuid4().hex[:8]}@example.com",
        hashed_password=hash_password("pw123456"),
        display_name=label,
    )


def _context(db, user_id, message, intent, provider, options=None, tools=None) -> SkillContext:
    return SkillContext(
        user_id=user_id,
        message=message,
        intent=intent,
        request_id=uuid.uuid4().hex,
        memory=[],
        tools=tools or ToolRegistry(),
        prompts=PromptManager(),
        llm=provider,
        options=options or {},
        db=db,
    )


def _write_pdf(path: Path, pages: list[str]) -> None:
    """Create a real PDF with one text page per string (empty string = blank page)."""
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text, fontsize=10)
    document.save(str(path))
    document.close()


@pytest.fixture
def uploads():
    """Create real files under the configured upload directory and clean them up."""
    base = get_settings().upload_dir
    created: list[Path] = []

    def _make(
        user_id: int,
        filename: str,
        *,
        data: bytes | None = None,
        pages: list[str] | None = None,
    ) -> Path:
        folder = base / str(user_id)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / filename
        if pages is not None:
            _write_pdf(path, pages)
        else:
            path.write_bytes(data or b"")
        created.append(path)
        return path

    yield _make

    for path in created:
        try:
            path.unlink()
        except OSError:
            pass


async def _create_document(db, *, user_id: int, path: Path, filename: str, mime: str):
    return await DocumentRepository(db).create(
        user_id=user_id,
        filename=filename,
        stored_path=str(path),
        file_size_bytes=path.stat().st_size if path.exists() else 1,
        mime_type=mime,
    )


# ---------------------------------------------------------------------------
# 1. Registration and duplicate prevention
# ---------------------------------------------------------------------------
def test_default_registry_registers_nine_tools():
    registry = build_default_tool_registry()
    names = [info.name for info in registry.list_tools()]
    assert len(registry) == 9
    assert set(names) == NINE_TOOLS


def test_every_tool_implements_base_tool_contract():
    registry = build_default_tool_registry()
    for tool in (registry.get(name) for name in NINE_TOOLS):
        assert isinstance(tool, BaseTool)
        assert tool.name
        assert tool.description
        assert tool.input_schema is not None
        assert asyncio.iscoroutinefunction(tool.run)


def test_duplicate_tool_registration_is_rejected():
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    with pytest.raises(DuplicateRegistrationError):
        registry.register(CalculatorTool())


def test_unknown_tool_lookup_raises():
    registry = ToolRegistry()
    with pytest.raises(AgentError):
        registry.get("does_not_exist")


# ---------------------------------------------------------------------------
# 2. CalculatorTool
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "expression,expected",
    [
        ("(2 + 3) * 4", 20),
        ("15% of 200", 30.0),
        ("2^10", 1024),
        ("sqrt(81) + 1", 10.0),
        ("50%", 0.5),
    ],
)
async def test_calculator_evaluates_safely(expression, expected):
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    result = await registry.execute("calculator", {"expression": expression})
    assert result["result"] == expected
    assert result["expression"] == expression


@pytest.mark.asyncio
async def test_calculator_rejects_division_by_zero():
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    with pytest.raises(AgentValidationError):
        await registry.execute("calculator", {"expression": "1 / 0"})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('echo hacked')",
        "open('secret.txt').read()",
        "x + 1",
        "lambda y: y",
        "1 if True else 2",
    ],
)
async def test_calculator_blocks_code_execution(expression):
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    with pytest.raises(AgentValidationError):
        await registry.execute("calculator", {"expression": expression})


@pytest.mark.asyncio
async def test_calculator_schema_validation():
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    with pytest.raises(AgentValidationError):
        await registry.execute("calculator", {"expression": ""})
    with pytest.raises(AgentValidationError):
        await registry.execute("calculator", {})
    with pytest.raises(AgentValidationError):
        await registry.execute("calculator", {"expression": "2+2", "precision": 99})


def test_calculator_input_schema_is_strict():
    model = CalculatorInput(expression="1+1")
    assert model.precision == 6


# ---------------------------------------------------------------------------
# 3. WebSearchTool
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_web_search_reports_unavailable_without_fabricating():
    registry = ToolRegistry()
    registry.register(WebSearchTool(provider=UnavailableSearchProvider()))
    result = await registry.execute("web_search", {"query": "photosynthesis"})
    assert result["available"] is False
    assert result["results"] == []
    assert "not configured" in result["message"].lower()


@pytest.mark.asyncio
async def test_web_search_returns_provider_results_with_sources():
    registry = ToolRegistry()
    registry.register(WebSearchTool(provider=FakeSearchProvider()))
    result = await registry.execute("web_search", {"query": "krebs cycle", "max_results": 1})
    assert result["available"] is True
    assert result["count"] == 1
    assert result["results"][0]["url"].startswith("https://example.edu/")


@pytest.mark.asyncio
async def test_web_search_provider_error_is_wrapped_without_leaking_details():
    registry = ToolRegistry()
    registry.register(WebSearchTool(provider=FailingSearchProvider()))
    with pytest.raises(ToolExecutionError) as excinfo:
        await registry.execute("web_search", {"query": "anything"})
    assert "web_search" in str(excinfo.value)
    assert "private token" not in str(excinfo.value)


@pytest.mark.asyncio
async def test_web_search_rejects_blank_query():
    registry = ToolRegistry()
    registry.register(WebSearchTool(provider=UnavailableSearchProvider()))
    with pytest.raises(AgentValidationError):
        await registry.execute("web_search", {"query": "   "})


def test_search_provider_configuration_requires_a_key():
    none_provider = build_search_provider(Settings(WEB_SEARCH_PROVIDER="none"))
    assert none_provider.available is False

    missing_key = build_search_provider(
        Settings(WEB_SEARCH_PROVIDER="tavily", WEB_SEARCH_API_KEY="")
    )
    assert missing_key.available is False
    assert "WEB_SEARCH_API_KEY" in missing_key.reason

    configured = build_search_provider(
        Settings(WEB_SEARCH_PROVIDER="tavily", WEB_SEARCH_API_KEY="test-key")
    )
    assert configured.available is True
    assert configured.name == "tavily"

    unknown = build_search_provider(Settings(WEB_SEARCH_PROVIDER="bogus"))
    assert unknown.available is False


# ---------------------------------------------------------------------------
# 4. PDFReaderTool
# ---------------------------------------------------------------------------
@requires_pymupdf
@pytest.mark.asyncio
async def test_pdf_reader_extracts_pages_with_page_numbers(db_session, uploads):
    user = await _create_user(db_session)
    path = uploads(
        user.id,
        "lecture.pdf",
        pages=["Photosynthesis converts light energy into chemical energy.", "Chlorophyll absorbs light."],
    )
    doc = await _create_document(
        db_session, user_id=user.id, path=path, filename="lecture.pdf", mime="application/pdf"
    )

    registry = ToolRegistry()
    registry.register(PDFReaderTool())
    result = await registry.execute(
        "pdf_reader", {"user_id": user.id, "db": db_session, "document_id": doc.id}
    )

    assert result["page_count"] == 2
    assert result["pages_read"] == 2
    assert [page["page"] for page in result["pages"]] == [1, 2]
    assert "Photosynthesis" in result["text"]
    assert "Chlorophyll" in result["text"]
    assert result["scanned_likely"] is False


@requires_pymupdf
@pytest.mark.asyncio
async def test_pdf_reader_handles_blank_scanned_pdf(db_session, uploads):
    user = await _create_user(db_session)
    path = uploads(user.id, "scan.pdf", pages=[""])
    doc = await _create_document(
        db_session, user_id=user.id, path=path, filename="scan.pdf", mime="application/pdf"
    )

    registry = ToolRegistry()
    registry.register(PDFReaderTool())
    result = await registry.execute(
        "pdf_reader", {"user_id": user.id, "db": db_session, "document_id": doc.id}
    )

    assert result["text"] == ""
    assert result["scanned_likely"] is True
    assert result["empty_pages"] == 1
    assert "scanned" in result["message"].lower()


@requires_pymupdf
@pytest.mark.asyncio
async def test_pdf_reader_enforces_document_ownership(db_session, uploads):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    path = uploads(owner.id, "private.pdf", pages=["Owner only material."])
    doc = await _create_document(
        db_session, user_id=owner.id, path=path, filename="private.pdf", mime="application/pdf"
    )

    registry = ToolRegistry()
    registry.register(PDFReaderTool())
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "pdf_reader", {"user_id": other.id, "db": db_session, "document_id": doc.id}
        )


@pytest.mark.asyncio
async def test_pdf_reader_rejects_non_pdf_and_traversal(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(PDFReaderTool())

    with pytest.raises(AgentValidationError):
        await registry.execute(
            "pdf_reader",
            {"user_id": user.id, "db": db_session, "file_path": "../../../etc/passwd"},
        )
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "pdf_reader", {"user_id": user.id, "db": db_session, "document_id": 99999}
        )


@pytest.mark.asyncio
async def test_pdf_reader_rejects_txt_document(db_session, uploads):
    user = await _create_user(db_session)
    path = uploads(user.id, "notes.txt", data=b"plain text")
    doc = await _create_document(
        db_session, user_id=user.id, path=path, filename="notes.txt", mime="text/plain"
    )

    registry = ToolRegistry()
    registry.register(PDFReaderTool())
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "pdf_reader", {"user_id": user.id, "db": db_session, "document_id": doc.id}
        )


# ---------------------------------------------------------------------------
# 5. DocumentSearchTool
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_document_search_finds_owned_chunks(db_session):
    user = await _create_user(db_session)
    repo = DocumentRepository(db_session)
    doc = await repo.create(
        user_id=user.id,
        filename="biology.txt",
        stored_path="unused.txt",
        file_size_bytes=10,
        mime_type="text/plain",
    )
    await repo.add_chunk(
        document_id=doc.id, user_id=user.id, chunk_index=0, content=SOURCE
    )

    registry = ToolRegistry()
    registry.register(DocumentSearchTool())
    result = await registry.execute(
        "document_search",
        {"user_id": user.id, "db": db_session, "query": "chlorophyll"},
    )

    assert result["count"] == 1
    assert result["semantic_search"] is False
    hit = result["results"][0]
    assert hit["document_name"] == "biology.txt"
    assert hit["chunk_index"] == 1
    assert "Chlorophyll" in hit["snippet"]


@pytest.mark.asyncio
async def test_document_search_isolates_students(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    repo = DocumentRepository(db_session)
    doc = await repo.create(
        user_id=owner.id,
        filename="owner.txt",
        stored_path="unused.txt",
        file_size_bytes=10,
        mime_type="text/plain",
    )
    await repo.add_chunk(
        document_id=doc.id, user_id=owner.id, chunk_index=0, content="Secret krebs cycle notes."
    )

    registry = ToolRegistry()
    registry.register(DocumentSearchTool())

    other_result = await registry.execute(
        "document_search", {"user_id": other.id, "db": db_session, "query": "krebs"}
    )
    assert other_result["count"] == 0

    direct = await registry.execute(
        "document_search",
        {"user_id": other.id, "db": db_session, "query": "krebs", "document_id": doc.id},
    )
    assert direct["count"] == 0
    assert "does not exist" in direct["message"]


@pytest.mark.asyncio
async def test_document_search_falls_back_to_text_file(db_session, uploads):
    user = await _create_user(db_session)
    path = uploads(
        user.id,
        "chapter.txt",
        data=b"The mitochondrion is the powerhouse of the cell and produces ATP.",
    )
    doc = await _create_document(
        db_session, user_id=user.id, path=path, filename="chapter.txt", mime="text/plain"
    )

    registry = ToolRegistry()
    registry.register(DocumentSearchTool())
    result = await registry.execute(
        "document_search",
        {"user_id": user.id, "db": db_session, "query": "powerhouse"},
    )

    assert result["count"] == 1
    assert result["results"][0]["document_id"] == doc.id
    assert result["results"][0]["page"] is None
    assert "powerhouse" in result["results"][0]["snippet"].lower()


@pytest.mark.asyncio
async def test_document_search_with_no_documents(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(DocumentSearchTool())
    result = await registry.execute(
        "document_search", {"user_id": user.id, "db": db_session, "query": "anything"}
    )
    assert result["count"] == 0
    assert "no documents" in result["message"].lower()


# ---------------------------------------------------------------------------
# 6. FlashcardTool
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_flashcard_tool_crud_lifecycle(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(FlashcardTool())

    created = await registry.execute(
        "flashcard_tool",
        {
            "user_id": user.id,
            "db": db_session,
            "action": "create",
            "title": "Biology",
            "cards": [
                {"front": "What is ATP?", "back": "An energy carrier."},
                {"front": "What is NADPH?", "back": "An electron carrier."},
            ],
        },
    )
    assert created["created"] == 2
    card_id = created["card_ids"][0]
    set_id = created["set_id"]

    listed_sets = await registry.execute(
        "flashcard_tool", {"user_id": user.id, "db": db_session, "action": "list_sets"}
    )
    assert listed_sets["total"] == 1
    assert listed_sets["sets"][0]["set_id"] == set_id

    listed_cards = await registry.execute(
        "flashcard_tool",
        {"user_id": user.id, "db": db_session, "action": "list_cards", "set_id": set_id},
    )
    assert len(listed_cards["cards"]) == 2

    updated = await registry.execute(
        "flashcard_tool",
        {
            "user_id": user.id,
            "db": db_session,
            "action": "update",
            "card_id": card_id,
            "front": "What does ATP stand for?",
        },
    )
    assert updated["front"] == "What does ATP stand for?"

    reviewed = await registry.execute(
        "flashcard_tool",
        {
            "user_id": user.id,
            "db": db_session,
            "action": "review",
            "card_id": card_id,
            "remembered": True,
        },
    )
    assert reviewed["box"] == 2
    assert reviewed["interval_days"] == 3

    deleted = await registry.execute(
        "flashcard_tool",
        {"user_id": user.id, "db": db_session, "action": "delete", "card_id": card_id},
    )
    assert deleted["deleted"] is True

    deleted_set = await registry.execute(
        "flashcard_tool",
        {"user_id": user.id, "db": db_session, "action": "delete", "set_id": set_id},
    )
    assert deleted_set["deleted"] is True
    assert (await db_session.execute(select(Flashcard))).scalars().all() == []


@pytest.mark.asyncio
async def test_flashcard_tool_is_user_scoped(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    registry = ToolRegistry()
    registry.register(FlashcardTool())

    created = await registry.execute(
        "flashcard_tool",
        {
            "user_id": owner.id,
            "db": db_session,
            "action": "create",
            "front": "Owner question?",
            "back": "Owner answer.",
        },
    )
    card_id = created["card_ids"][0]

    with pytest.raises(AgentValidationError):
        await registry.execute(
            "flashcard_tool",
            {"user_id": other.id, "db": db_session, "action": "get", "card_id": card_id},
        )
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "flashcard_tool",
            {"user_id": other.id, "db": db_session, "action": "delete", "card_id": card_id},
        )


@pytest.mark.asyncio
async def test_flashcard_tool_validates_question_and_answer(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(FlashcardTool())
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "flashcard_tool",
            {"user_id": user.id, "db": db_session, "action": "create", "front": "  ", "back": "x"},
        )


# ---------------------------------------------------------------------------
# 7. QuizGeneratorTool
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_quiz_generator_mock_builds_and_persists_questions(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(QuizGeneratorTool(provider=MockProvider()))

    result = await registry.execute(
        "quiz_generator",
        {
            "user_id": user.id,
            "db": db_session,
            "action": "generate",
            "source_text": SOURCE,
            "count": 3,
            "difficulty": "medium",
        },
    )

    assert result["question_count"] == 3
    quiz = (await db_session.execute(select(Quiz).where(Quiz.id == result["quiz_id"]))).scalars().first()
    assert quiz is not None and quiz.user_id == user.id
    questions = (
        await db_session.execute(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id))
    ).scalars().all()
    assert len(questions) == 3
    assert all(question.correct_answer for question in questions)
    assert all(question.explainer for question in questions)


@pytest.mark.asyncio
async def test_quiz_generator_mock_refuses_topic_only(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(QuizGeneratorTool(provider=MockProvider()))
    with pytest.raises(AgentError):
        await registry.execute(
            "quiz_generator",
            {"user_id": user.id, "db": db_session, "action": "generate", "topic": "biology"},
        )


@pytest.mark.asyncio
async def test_quiz_generator_uses_llm_questions(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(
        QuizGeneratorTool(provider=ScriptedProvider(), prompt_manager=PromptManager())
    )
    result = await registry.execute(
        "quiz_generator",
        {
            "user_id": user.id,
            "db": db_session,
            "action": "generate",
            "source_text": SOURCE,
            "count": 3,
            "difficulty": "hard",
        },
    )
    types = {question["question_type"] for question in result["questions"]}
    assert types == {"multiple_choice", "true_false", "short_answer"}
    assert result["fallback"] is False


@pytest.mark.asyncio
async def test_quiz_generator_save_get_list_and_validation(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(QuizGeneratorTool(provider=MockProvider()))

    saved = await registry.execute(
        "quiz_generator",
        {
            "user_id": user.id,
            "db": db_session,
            "action": "save",
            "title": "Saved quiz",
            "questions": [
                {
                    "type": "multiple_choice",
                    "prompt": "2 + 2?",
                    "options": ["3", "4", "5", "6"],
                    "correct_answer": "1",
                    "explanation": "2 + 2 = 4.",
                },
                {
                    "type": "true_false",
                    "prompt": "Water boils at 100 C at sea level.",
                    "correct_answer": "true",
                    "explanation": "Standard boiling point.",
                },
                {
                    "type": "short_answer",
                    "prompt": "Name the gas plants absorb.",
                    "correct_answer": "Carbon dioxide",
                    "explanation": "Used in photosynthesis.",
                },
            ],
        },
    )
    assert saved["question_count"] == 3

    fetched = await registry.execute(
        "quiz_generator",
        {"user_id": user.id, "db": db_session, "action": "get", "quiz_id": saved["quiz_id"]},
    )
    assert len(fetched["questions"]) == 3
    assert fetched["questions"][0]["correct_answer"] == "1"

    listed = await registry.execute(
        "quiz_generator", {"user_id": user.id, "db": db_session, "action": "list"}
    )
    assert listed["total"] == 1

    with pytest.raises(AgentValidationError):
        await registry.execute(
            "quiz_generator",
            {"user_id": user.id, "db": db_session, "action": "save", "questions": []},
        )


@pytest.mark.asyncio
async def test_quiz_generator_is_user_scoped(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    registry = ToolRegistry()
    registry.register(QuizGeneratorTool(provider=MockProvider()))
    saved = await registry.execute(
        "quiz_generator",
        {
            "user_id": owner.id,
            "db": db_session,
            "action": "save",
            "questions": [
                {
                    "type": "true_false",
                    "prompt": "Sky is blue.",
                    "correct_answer": "true",
                    "explanation": "Rayleigh scattering.",
                }
            ],
        },
    )
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "quiz_generator",
            {"user_id": other.id, "db": db_session, "action": "get", "quiz_id": saved["quiz_id"]},
        )


# ---------------------------------------------------------------------------
# 8. StudyPlanTool
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_study_plan_respects_daily_budget_and_is_idempotent(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(StudyPlanTool())
    exam = date.today() + timedelta(days=5)

    payload = {
        "user_id": user.id,
        "db": db_session,
        "action": "create",
        "subjects": ["Biology", "Mathematics"],
        "exam_date": exam,
        "daily_minutes": 120,
        "difficulty": 4,
    }
    first = await registry.execute("study_plan_tool", payload)
    assert first["total_tasks"] > 0
    assert first["horizon_days"] == 6
    for day, tasks in first["scheduled"].items():
        assert sum(task["duration_minutes"] for task in tasks) <= 120

    tasks_before = (await db_session.execute(select(StudyTask))).scalars().all()
    assert len(tasks_before) == first["total_tasks"]

    second = await registry.execute("study_plan_tool", payload)
    tasks_after = (await db_session.execute(select(StudyTask))).scalars().all()
    assert len(tasks_after) == second["total_tasks"]
    assert len(tasks_after) == len(tasks_before)


@pytest.mark.asyncio
async def test_study_plan_list_get_and_complete(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(StudyPlanTool())
    created = await registry.execute(
        "study_plan_tool",
        {
            "user_id": user.id,
            "db": db_session,
            "action": "create",
            "subjects": ["Biology"],
            "exam_date": date.today() + timedelta(days=4),
            "daily_minutes": 90,
        },
    )
    plan_id = created["plans"][0]["plan_id"]
    first_day = sorted(created["scheduled"].keys())[0]
    task_id = created["scheduled"][first_day][0]["task_id"]

    listed = await registry.execute(
        "study_plan_tool", {"user_id": user.id, "db": db_session, "action": "list"}
    )
    assert listed["plans"][0]["plan_id"] == plan_id

    fetched = await registry.execute(
        "study_plan_tool",
        {"user_id": user.id, "db": db_session, "action": "get", "plan_id": plan_id},
    )
    assert fetched["tasks"]

    completed = await registry.execute(
        "study_plan_tool",
        {"user_id": user.id, "db": db_session, "action": "complete_task", "task_id": task_id},
    )
    assert completed["status"] == "completed"


@pytest.mark.asyncio
async def test_study_plan_requires_exam_date_and_isolates_users(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    registry = ToolRegistry()
    registry.register(StudyPlanTool())

    with pytest.raises(AgentValidationError):
        await registry.execute(
            "study_plan_tool",
            {"user_id": owner.id, "db": db_session, "action": "create", "subjects": ["Biology"]},
        )

    created = await registry.execute(
        "study_plan_tool",
        {
            "user_id": owner.id,
            "db": db_session,
            "action": "create",
            "subjects": ["Biology"],
            "exam_date": date.today() + timedelta(days=3),
        },
    )
    plan_id = created["plans"][0]["plan_id"]
    task_id = created["scheduled"][sorted(created["scheduled"])[0]][0]["task_id"]

    with pytest.raises(AgentValidationError):
        await registry.execute(
            "study_plan_tool",
            {"user_id": other.id, "db": db_session, "action": "get", "plan_id": plan_id},
        )
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "study_plan_tool",
            {"user_id": other.id, "db": db_session, "action": "complete_task", "task_id": task_id},
        )


# ---------------------------------------------------------------------------
# 9. ProgressDatabaseTool
# ---------------------------------------------------------------------------
async def _seed_progress(db, user_id: int) -> None:
    progress = ProgressRepository(db)
    biology = await progress.get_or_create(user_id=user_id, topic="Biology")
    biology.mastery_score = 80.0
    biology.total_quizzes_taken = 2
    biology.total_flashcard_reviews = 4
    calculus = await progress.get_or_create(user_id=user_id, topic="Calculus")
    calculus.mastery_score = 40.0

    quiz_repo = QuizRepository(db)
    quiz = await quiz_repo.create_quiz(
        user_id=user_id, title="Seed quiz", difficulty="medium", question_count=2
    )
    await quiz_repo.record_attempt(
        user_id=user_id, quiz_id=quiz.id, score_percentage=50.0, answers_json="{}"
    )

    planner = PlannerRepository(db)
    plan = await planner.upsert_plan(
        user_id=user_id,
        exam_date=date.today() + timedelta(days=5),
        course_name="Biology",
        difficulty=3,
    )
    await planner.add_task(
        user_id=user_id,
        study_plan_id=plan.id,
        task_date=date.today(),
        task_type="review_notes",
        title="Review",
        duration_minutes=30,
    )
    done = await planner.add_task(
        user_id=user_id,
        study_plan_id=plan.id,
        task_date=date.today(),
        task_type="take_quiz",
        title="Quiz",
        duration_minutes=30,
    )
    await planner.update_task_status(done, "completed")

    flashcards = FlashcardRepository(db)
    await flashcards.create_set(user_id=user_id, title="Biology cards")


@pytest.mark.asyncio
async def test_progress_tool_computes_real_statistics(db_session):
    user = await _create_user(db_session)
    await _seed_progress(db_session, user.id)
    registry = ToolRegistry()
    registry.register(ProgressDatabaseTool())

    result = await registry.execute(
        "progress_db", {"user_id": user.id, "db": db_session, "action": "collect"}
    )
    metrics = result["metrics"]
    assert result["insufficient_data"] is False
    assert metrics["average_mastery"] == 60.0
    assert metrics["average_quiz_score"] == 50.0
    assert metrics["task_completion_rate"] == 50.0
    assert metrics["composite_indicator"] == 55.0
    assert metrics["flashcard_reviews"] == 4
    assert result["strong_topics"] == ["Biology"]
    assert result["weak_topics"] == ["Calculus"]


@pytest.mark.asyncio
async def test_progress_tool_empty_account_reports_insufficient_data(db_session):
    user = await _create_user(db_session)
    registry = ToolRegistry()
    registry.register(ProgressDatabaseTool())
    result = await registry.execute(
        "progress_db", {"user_id": user.id, "db": db_session, "action": "collect"}
    )
    assert result["data_points"] == 0
    assert result["insufficient_data"] is True
    assert result["metrics"]["average_mastery"] is None


@pytest.mark.asyncio
async def test_progress_tool_is_isolated_and_supports_actions(db_session):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    await _seed_progress(db_session, owner.id)
    registry = ToolRegistry()
    registry.register(ProgressDatabaseTool())

    other_collect = await registry.execute(
        "progress_db", {"user_id": other.id, "db": db_session, "action": "collect"}
    )
    assert other_collect["insufficient_data"] is True

    other_scores = await registry.execute(
        "progress_db", {"user_id": other.id, "db": db_session, "action": "quiz_scores"}
    )
    assert other_scores["total"] == 0

    owner_scores = await registry.execute(
        "progress_db", {"user_id": owner.id, "db": db_session, "action": "quiz_scores"}
    )
    assert owner_scores["total"] == 1

    owner_tasks = await registry.execute(
        "progress_db", {"user_id": owner.id, "db": db_session, "action": "completed_tasks"}
    )
    assert owner_tasks["completed_tasks"] == 1

    owner_progress = await registry.execute(
        "progress_db", {"user_id": owner.id, "db": db_session, "action": "learning_progress"}
    )
    assert {row["topic"] for row in owner_progress["topics"]} == {"Biology", "Calculus"}


# ---------------------------------------------------------------------------
# 10. FileManagerTool
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_file_manager_lists_and_inspects_metadata(db_session, uploads):
    user = await _create_user(db_session)
    path = uploads(user.id, "notes.txt", data=b"hello")
    doc = await _create_document(
        db_session, user_id=user.id, path=path, filename="notes.txt", mime="text/plain"
    )
    registry = ToolRegistry()
    registry.register(FileManagerTool())

    listed = await registry.execute(
        "file_manager", {"user_id": user.id, "db": db_session, "action": "list"}
    )
    assert listed["total"] == 1
    assert listed["documents"][0]["filename"] == "notes.txt"
    assert listed["documents"][0]["file_exists"] is True
    assert "absolute" not in str(listed).lower()

    metadata = await registry.execute(
        "file_manager",
        {"user_id": user.id, "db": db_session, "action": "get", "document_id": doc.id},
    )
    assert metadata["document_id"] == doc.id
    assert metadata["relative_path"] == f"{user.id}/notes.txt"

    exists = await registry.execute(
        "file_manager",
        {"user_id": user.id, "db": db_session, "action": "exists", "document_id": doc.id},
    )
    assert exists["file_exists"] is True

    validated = await registry.execute(
        "file_manager",
        {"user_id": user.id, "db": db_session, "action": "validate_path", "file_path": "notes.txt"},
    )
    assert validated["valid"] is True
    assert validated["exists"] is True


@pytest.mark.asyncio
async def test_file_manager_blocks_traversal_and_other_students(db_session, uploads):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    uploads(owner.id, "secret.txt", data=b"owner data")
    registry = ToolRegistry()
    registry.register(FileManagerTool())

    with pytest.raises(AgentValidationError):
        await registry.execute(
            "file_manager",
            {
                "user_id": other.id,
                "db": db_session,
                "action": "validate_path",
                "file_path": f"../{owner.id}/secret.txt",
            },
        )
    with pytest.raises(AgentValidationError):
        await registry.execute(
            "file_manager",
            {
                "user_id": other.id,
                "db": db_session,
                "action": "validate_path",
                "file_path": "../../outside.txt",
            },
        )


@pytest.mark.asyncio
async def test_file_manager_deletes_owned_document_only(db_session, uploads):
    owner = await _create_user(db_session, "owner")
    other = await _create_user(db_session, "other")
    path = uploads(owner.id, "temp.txt", data=b"temporary")
    doc = await _create_document(
        db_session, user_id=owner.id, path=path, filename="temp.txt", mime="text/plain"
    )
    registry = ToolRegistry()
    registry.register(FileManagerTool())

    with pytest.raises(AgentValidationError):
        await registry.execute(
            "file_manager",
            {"user_id": other.id, "db": db_session, "action": "delete", "document_id": doc.id},
        )
    assert path.exists()

    deleted = await registry.execute(
        "file_manager",
        {"user_id": owner.id, "db": db_session, "action": "delete", "document_id": doc.id},
    )
    assert deleted["deleted"] is True
    assert not path.exists()
    assert await DocumentRepository(db_session).get_by_id(doc.id, user_id=owner.id) is None


# ---------------------------------------------------------------------------
# 11. Registry execution safety
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_registry_enforces_timeout():
    registry = ToolRegistry()
    registry.register(SlowTool())
    with pytest.raises(ToolExecutionError):
        await registry.execute("slow_tool", {})


@pytest.mark.asyncio
async def test_registry_wraps_unexpected_tool_errors():
    class BrokenTool(BaseTool):
        name = "broken_tool"
        description = "Raises an unexpected error."

        async def run(self, payload):
            raise RuntimeError("secret internal detail")

    registry = ToolRegistry()
    registry.register(BrokenTool())
    with pytest.raises(ToolExecutionError) as excinfo:
        await registry.execute("broken_tool", {})
    assert "secret internal detail" not in str(excinfo.value)


@pytest.mark.asyncio
async def test_registry_preserves_intentional_tool_error_message():
    """Step 11 regression: an actionable SkillUnavailableError message must
    reach the user instead of a bare exception class name."""

    class UnavailableTool(BaseTool):
        name = "unavailable_tool"
        description = "Raises an intentional, user-facing error."

        async def run(self, payload):
            raise SkillUnavailableError(
                "Paste the study material (80+ characters) to generate a quiz."
            )

    registry = ToolRegistry()
    registry.register(UnavailableTool())
    with pytest.raises(SkillUnavailableError) as excinfo:
        await registry.execute("unavailable_tool", {})
    assert "Paste the study material" in str(excinfo.value)
    assert "SkillUnavailableError" not in str(excinfo.value)


# ---------------------------------------------------------------------------
# 12. Skill-to-tool integration
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_homework_skill_invokes_calculator_only_when_needed(db_session):
    user = await _create_user(db_session)
    registry = build_default_tool_registry(provider=MockProvider())
    result = await HomeworkHelperSkill().execute(
        _context(
            db_session,
            user.id,
            "what is 15% of 200",
            Intents.HOMEWORK_HELP,
            MockProvider(),
            tools=registry,
        )
    )
    assert result.tools_used == ["calculator"]
    assert result.metadata["calculation"]["result"] == 30.0
    assert "30.0" in result.text


@pytest.mark.asyncio
async def test_homework_skill_does_not_call_tools_for_plain_question(db_session):
    user = await _create_user(db_session)
    registry = build_default_tool_registry(provider=MockProvider())
    result = await HomeworkHelperSkill().execute(
        _context(
            db_session,
            user.id,
            "help me understand cell division",
            Intents.HOMEWORK_HELP,
            MockProvider(),
            tools=registry,
        )
    )
    assert result.tools_used == []


@pytest.mark.asyncio
async def test_homework_skill_uses_document_search_when_requested(db_session):
    user = await _create_user(db_session)
    repo = DocumentRepository(db_session)
    doc = await repo.create(
        user_id=user.id,
        filename="bio.txt",
        stored_path="unused.txt",
        file_size_bytes=1,
        mime_type="text/plain",
    )
    await repo.add_chunk(
        document_id=doc.id, user_id=user.id, chunk_index=0, content=SOURCE
    )
    registry = build_default_tool_registry(provider=MockProvider())
    result = await HomeworkHelperSkill().execute(
        _context(
            db_session,
            user.id,
            "help me understand this passage",
            Intents.HOMEWORK_HELP,
            MockProvider(),
            options={"document_query": "photosynthesis"},
            tools=registry,
        )
    )
    assert result.tools_used == ["document_search"]


@pytest.mark.asyncio
async def test_homework_skill_web_search_unavailable_is_reported(db_session):
    user = await _create_user(db_session)
    registry = build_default_tool_registry(
        provider=MockProvider(), search_provider=UnavailableSearchProvider()
    )
    result = await HomeworkHelperSkill().execute(
        _context(
            db_session,
            user.id,
            "please look this up online",
            Intents.HOMEWORK_HELP,
            MockProvider(),
            options={"use_web": True},
            tools=registry,
        )
    )
    assert "web_search" not in result.tools_used
    assert any("not configured" in warning.lower() for warning in result.warnings)


@requires_pymupdf
@pytest.mark.asyncio
async def test_notes_skill_uses_pdf_reader_for_unparsed_document(db_session, uploads):
    user = await _create_user(db_session)
    path = uploads(
        user.id,
        "chapter.pdf",
        pages=[
            "Photosynthesis is the process by which plants convert light energy into "
            "chemical energy. Chlorophyll absorbs light in the visible spectrum."
        ],
    )
    doc = await _create_document(
        db_session, user_id=user.id, path=path, filename="chapter.pdf", mime="application/pdf"
    )
    registry = build_default_tool_registry(provider=MockProvider())
    result = await AINotesSkill().execute(
        _context(
            db_session,
            user.id,
            "generate notes from my document",
            Intents.GENERATE_NOTES,
            MockProvider(),
            options={"document_id": doc.id},
            tools=registry,
        )
    )
    assert result.tools_used == ["pdf_reader"]
    assert "Photosynthesis" in result.text


@pytest.mark.asyncio
async def test_flashcard_skill_uses_flashcard_tool(db_session):
    user = await _create_user(db_session)
    registry = build_default_tool_registry(provider=MockProvider())
    result = await FlashcardSkill().execute(
        _context(
            db_session,
            user.id,
            "make 2 flashcards",
            Intents.GENERATE_FLASHCARDS,
            MockProvider(),
            options={"source_text": SOURCE, "count": 2},
            tools=registry,
        )
    )
    assert result.tools_used == ["flashcard_tool"]
    assert len(
        (await db_session.execute(select(Flashcard))).scalars().all()
    ) == 2


@pytest.mark.asyncio
async def test_test_prep_skill_uses_quiz_generator(db_session):
    user = await _create_user(db_session)
    registry = build_default_tool_registry(
        provider=ScriptedProvider(), prompt_manager=PromptManager()
    )
    result = await TestPrepSkill().execute(
        _context(
            db_session,
            user.id,
            "quiz me on biology",
            Intents.TEST_PREPARATION,
            ScriptedProvider(),
            options={"source_text": SOURCE, "count": 3},
            tools=registry,
        )
    )
    assert result.tools_used == ["quiz_generator"]
    assert result.metadata["question_count"] == 3


@pytest.mark.asyncio
async def test_study_planner_skill_uses_study_plan_tool(db_session):
    user = await _create_user(db_session)
    registry = build_default_tool_registry(provider=MockProvider())
    result = await StudyPlannerSkill().execute(
        _context(
            db_session,
            user.id,
            "create a study plan",
            Intents.CREATE_STUDY_PLAN,
            MockProvider(),
            options={
                "subjects": ["Biology"],
                "deadline": (date.today() + timedelta(days=4)).isoformat(),
                "daily_hours": 1,
            },
            tools=registry,
        )
    )
    assert result.tools_used == ["study_plan_tool"]
    assert result.metadata["plans"]


@pytest.mark.asyncio
async def test_progress_skill_uses_progress_database_tool(db_session):
    user = await _create_user(db_session)
    await _seed_progress(db_session, user.id)
    registry = build_default_tool_registry(provider=MockProvider())
    result = await ProgressAnalysisSkill().execute(
        _context(
            db_session,
            user.id,
            "analyze my progress",
            Intents.ANALYZE_PROGRESS,
            MockProvider(),
            tools=registry,
        )
    )
    assert result.tools_used == ["progress_db"]
    assert result.metadata["metrics"]["average_mastery"] == 60.0
