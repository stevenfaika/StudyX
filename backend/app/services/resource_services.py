"""Notes, flashcard, quiz, planner, progress, homework, and stub agent services.

AI-dependent functions use deterministic placeholders that return structured
Pydantic-compatible responses so the API contract is demonstrable. The real
agent layer (from docs/architecture/agent-architecture.md) will swap these
implementations in a later step by replacing the service internals only.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.repositories.resource_repositories import (
    FlashcardRepository,
    HomeworkRepository,
    NotesRepository,
    PlannerRepository,
    ProgressRepository,
    QuizRepository,
)
from app.repositories.document_repository import DocumentRepository
from app.schemas.resource import (
    FlashcardGenerateRequest,
    FlashcardResponse,
    FlashcardReviewRequest,
    FlashcardSetDetailResponse,
    FlashcardSetResponse,
    FlashcardUpdateRequest,
    HomeworkStartRequest,
    NotesGenerateRequest,
    NotesResponse,
    NotesUpdateRequest,
    QuizAttemptRequest,
    QuizAttemptResponse,
    QuizGenerateRequest,
    QuizResponse,
    ExamsUpsertRequest,
    StudyPlanResponse,
    StudyTaskResponse,
    DashboardResponse,
    LearningProgressResponse,
)
from app.schemas.resource import (
    PerQuestionResult,
    QuizQuestionResponse,
    QuizDetailResponse,
    TaskUpdateRequest,
)
from app.utils.errors import AppError, bad_request, forbidden, not_found
from app.utils.pagination import paginate


settings = get_settings()


# ======================================================================
# Notes (stub — deterministic placeholder generation)
# ======================================================================
class NotesService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = NotesRepository(db)
        self.documents = DocumentRepository(db)

    async def generate(self, *, user_id: int, body: NotesGenerateRequest) -> NotesResponse:
        source_text: str | None = None
        if body.source_document_id is not None:
            doc = await self.documents.get_by_id(body.source_document_id)
            if not doc or doc.user_id != user_id:
                raise not_found("Document", error_code="DOC_NOT_FOUND")
            source_text = (doc.course_tag or "") + " — " + doc.filename
        else:
            source_text = body.source_text or ""

        style = body.style
        style_map = {
            "concise": ("Concise Notes", 5),
            "detailed": ("Detailed Outline", 10),
            "exam_focused": ("Exam-Focused", 8),
        }
        title, bullets = style_map.get(style, style_map["concise"])
        content_lines = [f"# {title}", ""]
        for i in range(bullets):
            content_lines.append(f"- **Stub section {i+1}**: placeholder content derived from '{source_text[:80]}...'")
        content = "\n".join(content_lines)

        note = await self.repo.create(
            user_id=user_id,
            title=title,
            content=content,
            style=style,
            source_document_id=body.source_document_id,
            key_terms="stub, placeholder, step3",
            topic_tags="stub",
        )
        return NotesResponse.model_validate(note)

    async def list(self, *, user_id: int, page: int = 1, page_size: int = 20):
        items, total = await self.repo.list_for_user(user_id, page=page, page_size=page_size)
        return paginate([NotesResponse.model_validate(n) for n in items], total, page, page_size)

    async def get(self, *, user_id: int, note_id: int) -> NotesResponse:
        note = await self.repo.get_by_id(note_id, user_id=user_id)
        if not note:
            raise not_found("Note", error_code="NOTE_NOT_FOUND")
        return NotesResponse.model_validate(note)

    async def update(self, *, user_id: int, note_id: int, body: NotesUpdateRequest) -> NotesResponse:
        note = await self.repo.get_by_id(note_id, user_id=user_id)
        if not note:
            raise not_found("Note", error_code="NOTE_NOT_FOUND")
        fields = body.model_dump(exclude_unset=True)
        if fields:
            fields["is_edited"] = True
        note = await self.repo.update(note, **fields)
        return NotesResponse.model_validate(note)

    async def delete(self, *, user_id: int, note_id: int) -> None:
        note = await self.repo.get_by_id(note_id, user_id=user_id)
        if not note:
            raise not_found("Note", error_code="NOTE_NOT_FOUND")
        await self.repo.delete(note)


# ======================================================================
# Flashcards (stub — deterministic Q/A generation)
# ======================================================================
class FlashcardService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = FlashcardRepository(db)

    async def generate(self, *, user_id: int, body: FlashcardGenerateRequest) -> FlashcardSetResponse:
        fc_set = await self.repo.create_set(
            user_id=user_id,
            title=f"Flashcards — {datetime.now(timezone.utc).date()}",
            source_document_id=body.source_document_id,
            source_notes_id=body.source_notes_id,
        )
        today = datetime.now(timezone.utc).date()
        for i in range(body.count):
            card_type = body.card_types[i % len(body.card_types)] if body.card_types else "QA"
            front = f"Stub question {i+1}: define concept X{i+1}"
            if card_type == "cloze":
                front = f"Concept X{i+1} is a field of {{study}} that deals with Y{i+1}."
            back = f"Placeholder answer for concept X{i+1} (stub generation)."
            next_date = today + timedelta(days=1)  # initial SRS = 1 day
            await self.repo.add_card(
                user_id=user_id,
                flashcard_set_id=fc_set.id,
                card_type=card_type,
                front_text=front,
                back_text=back,
                next_review_date=next_date,
            )
        fc_set_model = FlashcardSetResponse.model_validate(fc_set)
        fc_set_model.card_count = body.count
        return fc_set_model

    async def list_sets(self, *, user_id: int, page: int = 1, page_size: int = 20):
        items, total = await self.repo.list_sets(user_id, page=page, page_size=page_size)
        result = []
        for s in items:
            r = FlashcardSetResponse.model_validate(s)
            r.card_count = len(s.flashcards) if hasattr(s, "flashcards") else 0
            result.append(r)
        return paginate(result, total, page, page_size)

    async def get_set(self, *, user_id: int, set_id: int) -> FlashcardSetDetailResponse:
        fc_set = await self.repo.get_set_with_cards(set_id, user_id)
        if not fc_set:
            raise not_found("FlashcardSet", error_code="FC_SET_NOT_FOUND")
        detail = FlashcardSetDetailResponse.model_validate(fc_set)
        detail.card_count = len(fc_set.flashcards)
        detail.flashcards = [FlashcardResponse.model_validate(c) for c in fc_set.flashcards]
        return detail

    async def list_due(self, *, user_id: int) -> list[FlashcardResponse]:
        cards = await self.repo.list_due_today(user_id)
        return [FlashcardResponse.model_validate(c) for c in cards]

    async def review(
        self, *, user_id: int, card_id: int, body: FlashcardReviewRequest
    ) -> FlashcardResponse:
        card = await self.repo.get_card(card_id, user_id)
        if not card:
            raise not_found("Flashcard", error_code="FC_NOT_FOUND")
        # Simple SRS: box++ if remembered, reset to 1 if not.
        if body.remembered:
            card.box = min(card.box + 1, 5)
        else:
            card.box = max(1, card.box - 1)
        intervals = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
        card.next_review_date = datetime.now(timezone.utc).date() + timedelta(days=intervals.get(card.box, 1))
        card.last_reviewed = datetime.now(timezone.utc)
        return FlashcardResponse.model_validate(card)

    async def update_card(
        self, *, user_id: int, card_id: int, body: FlashcardUpdateRequest
    ) -> FlashcardResponse:
        card = await self.repo.get_card(card_id, user_id)
        if not card:
            raise not_found("Flashcard", error_code="FC_NOT_FOUND")
        await self.repo.update_card(
            card,
            front_text=body.front_text,
            back_text=body.back_text,
            card_type=body.card_type,
        )
        return FlashcardResponse.model_validate(card)

    async def delete_card(self, *, user_id: int, card_id: int) -> None:
        card = await self.repo.get_card(card_id, user_id)
        if not card:
            raise not_found("Flashcard", error_code="FC_NOT_FOUND")
        await self.repo.delete_card(card)

    async def delete_set(self, *, user_id: int, set_id: int) -> None:
        fc_set = await self.repo.get_set_with_cards(set_id, user_id)
        if not fc_set:
            raise not_found("FlashcardSet", error_code="FC_SET_NOT_FOUND")
        await self.repo.delete_set(fc_set)


# ======================================================================
# Quizzes (stub — deterministic question generation)
# ======================================================================
class QuizService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = QuizRepository(db)
        self.documents = DocumentRepository(db)
        self.progress = ProgressRepository(db)

    async def generate(self, *, user_id: int, body: QuizGenerateRequest) -> QuizResponse:
        # Validate source doc ownership (but don't fail if empty — stub mode still works).
        for did in body.source_document_ids:
            doc = await self.documents.get_by_id(did)
            if doc and doc.user_id != user_id:
                raise forbidden("Access denied", error_code="DOC_FORBIDDEN")

        quiz = await self.repo.create_quiz(
            user_id=user_id,
            title=f"Stub Quiz — {datetime.now(timezone.utc).date()}",
            difficulty=body.difficulty,
            question_count=body.num_questions,
            source_document_ids=json.dumps(body.source_document_ids),
        )

        question_type = body.question_types[0] if body.question_types else "multiple_choice"
        for i in range(body.num_questions):
            if question_type == "multiple_choice":
                options = ["A. Option Alpha", "B. Option Beta", "C. Option Gamma", "D. Option Delta"]
                correct_index = i % 4
                await self.repo.add_question(
                    quiz.id,
                    question_index=i,
                    question_type="multiple_choice",
                    prompt=f"Stub MCQ {i+1}: Which option correctly describes concept X{i+1}?",
                    correct_answer=str(correct_index),
                    explainer=f"Correct option {chr(ord('A')+correct_index)} is right because ... (stub explainer).",
                    options=json.dumps(options),
                    topic_tag=f"topic_{(i % 3) + 1}",
                )
            elif question_type == "true_false":
                correct_bool = "true" if i % 2 == 0 else "false"
                await self.repo.add_question(
                    quiz.id,
                    question_index=i,
                    question_type="true_false",
                    prompt=f"Stub TF {i+1}: Concept X{i+1} is always true.",
                    correct_answer=correct_bool,
                    explainer=f"Concept X{i+1} is {correct_bool} because ... (stub explainer).",
                    topic_tag=f"topic_{(i % 3) + 1}",
                )
            else:  # short_answer
                await self.repo.add_question(
                    quiz.id,
                    question_index=i,
                    question_type="short_answer",
                    prompt=f"Stub SA {i+1}: Briefly explain concept X{i+1}.",
                    correct_answer=f"Concept X{i+1} is ... (stub reference answer).",
                    explainer="Reference answer provided as guidance.",
                    topic_tag=f"topic_{(i % 3) + 1}",
                )
        return QuizResponse.model_validate(quiz)

    async def list(self, *, user_id: int, page: int = 1, page_size: int = 20):
        items, total = await self.repo.list_for_user(user_id, page=page, page_size=page_size)
        return paginate([QuizResponse.model_validate(q) for q in items], total, page, page_size)

    async def get(self, *, user_id: int, quiz_id: int) -> QuizDetailResponse:
        quiz = await self.repo.get_quiz_with_questions(quiz_id, user_id)
        if not quiz:
            raise not_found("Quiz", error_code="QUIZ_NOT_FOUND")
        detail = QuizDetailResponse.model_validate(quiz)
        detail.questions = [QuizQuestionResponse.model_validate(q) for q in quiz.questions]
        return detail

    async def take_attempt(
        self, *, user_id: int, quiz_id: int, body: QuizAttemptRequest
    ) -> QuizAttemptResponse:
        quiz = await self.repo.get_quiz_with_questions(quiz_id, user_id)
        if not quiz:
            raise not_found("Quiz", error_code="QUIZ_NOT_FOUND")

        results: list[PerQuestionResult] = []
        correct_count = 0
        questions_by_index = {q.question_index: q for q in quiz.questions}

        for idx, question in questions_by_index.items():
            raw_student = body.answers.get(idx)
            # Coerce list answer to string (MCQ multi-select not used in stubs).
            student_answer = raw_student if isinstance(raw_student, str) else (
                raw_student[0] if raw_student else ""
            )
            correct = False
            if question.question_type in ("multiple_choice", "true_false"):
                correct = str(student_answer).strip().lower() == question.correct_answer.strip().lower()
            else:
                # Short-answer stub: accept any non-empty as partially correct.
                correct = bool(str(student_answer).strip())

            if correct:
                correct_count += 1
            results.append(
                PerQuestionResult(
                    question_index=idx,
                    question_type=question.question_type,
                    correct=correct,
                    student_answer=student_answer,
                    correct_answer=question.correct_answer,
                    explainer=question.explainer,
                )
            )

        score = (correct_count / max(len(quiz.questions), 1)) * 100.0

        attempt = await self.repo.record_attempt(
            user_id=user_id,
            quiz_id=quiz.id,
            score_percentage=score,
            answers_json=json.dumps({str(k): v for k, v in body.answers.items()}, default=str),
            duration_seconds=body.duration_seconds,
        )

        # Update mastery per topic tag (+10/-5 signal per question).
        for idx, question in questions_by_index.items():
            lp = await self.progress.get_or_create(user_id=user_id, topic=question.topic_tag or f"quiz_{quiz.id}")
            delta = 10.0 if any(r.question_index == idx and r.correct for r in results) else -5.0
            await self.progress.update_mastery(lp, delta, quiz_signal=True)

        response = QuizAttemptResponse.model_validate(attempt)
        response.per_question_results = results
        return response

    async def list_attempts(
        self, *, user_id: int, quiz_id: int | None = None, page: int = 1, page_size: int = 20
    ):
        items, total = await self.repo.list_attempts(
            user_id, quiz_id=quiz_id, page=page, page_size=page_size
        )
        return paginate([QuizAttemptResponse.model_validate(a) for a in items], total, page, page_size)


# ======================================================================
# Planner (real CRUD with simple prioritization)
# ======================================================================
class PlannerService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = PlannerRepository(db)

    async def upsert_exams(self, *, user_id: int, body: ExamsUpsertRequest) -> list[StudyPlanResponse]:
        # Mark all active plans inactive first, then re-create / update.
        await self.repo.deactivate_old_plans(user_id, keep_ids=[])
        kept_plan_ids: list[int] = []
        for exam in body.exams:
            plan = await self.repo.upsert_plan(
                user_id=user_id,
                exam_date=exam.exam_date,
                course_name=exam.course_name,
                difficulty=exam.difficulty,
            )
            kept_plan_ids.append(plan.id)
            await self.repo.delete_plan_tasks(plan.id)
            # Generate simple daily tasks from now until exam.
            await self._generate_daily_tasks(user_id, plan)

        # Deactivate any plans we did not keep.
        await self.repo.deactivate_old_plans(user_id, keep_ids=kept_plan_ids)

        plans = await self.repo.list_active_plans(user_id)
        return [StudyPlanResponse.model_validate(p) for p in plans]

    async def today(self, *, user_id: int) -> list[StudyTaskResponse]:
        today = datetime.now(timezone.utc).date()
        tasks = await self.repo.list_tasks_for_date(user_id, today)
        return [StudyTaskResponse.model_validate(t) for t in tasks]

    async def update_task(
        self, *, user_id: int, task_id: int, body: TaskUpdateRequest
    ) -> StudyTaskResponse:
        task = await self.repo.get_task(task_id, user_id)
        if not task:
            raise not_found("StudyTask", error_code="PLAN_TASK_NOT_FOUND")
        task = await self.repo.update_task_status(task, body.status)
        return StudyTaskResponse.model_validate(task)

    async def delete_task(self, *, user_id: int, task_id: int) -> None:
        task = await self.repo.get_task(task_id, user_id)
        if not task:
            raise not_found("StudyTask", error_code="PLAN_TASK_NOT_FOUND")
        await self.repo.delete_task(task)

    async def week(self, *, user_id: int) -> dict[str, list[StudyTaskResponse]]:
        from datetime import timedelta
        today = datetime.now(timezone.utc).date()
        result: dict[str, list[StudyTaskResponse]] = {}
        for i in range(7):
            day = today + timedelta(days=i)
            tasks = await self.repo.list_tasks_for_date(user_id, day)
            result[day.isoformat()] = [StudyTaskResponse.model_validate(t) for t in tasks]
        return result

    async def _generate_daily_tasks(self, user_id: int, plan) -> None:
        from datetime import timedelta
        start = datetime.now(timezone.utc).date()
        exam_date = plan.exam_date
        days_until = max((exam_date - start).days, 0)
        # Spread N tasks across remaining days.
        tasks_total = max(3, days_until)
        per_day = max(1, tasks_total // max(days_until, 1))
        written = 0
        offset = 0
        while written < tasks_total and offset <= days_until:
            day = start + timedelta(days=offset)
            for _ in range(per_day):
                if written >= tasks_total:
                    return
                await self.repo.add_task(
                    user_id=user_id,
                    study_plan_id=plan.id,
                    task_date=day,
                    task_type="review_notes",
                    title=f"{plan.course_name} — daily review (D-{days_until - offset})",
                    duration_minutes=25,
                )
                written += 1
            offset += 1


# ======================================================================
# Progress (dashboard aggregation)
# ======================================================================
class ProgressService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ProgressRepository(db)
        self.quiz_repo = QuizRepository(db)
        self.flashcard_repo = FlashcardRepository(db)

    async def topics(self, *, user_id: int) -> list[LearningProgressResponse]:
        rows = await self.repo.list_for_user(user_id)
        return [LearningProgressResponse.model_validate(r) for r in rows]

    async def dashboard(self, *, user_id: int) -> DashboardResponse:
        topics = await self.repo.list_for_user(user_id)
        avg_mastery = (
            sum(t.mastery_score for t in topics) / len(topics) if topics else 0.0
        )
        attempts, _ = await self.quiz_repo.list_attempts(user_id, page=1, page_size=100)
        avg_quiz_score = (
            sum(a.score_percentage for a in attempts) / len(attempts) if attempts else 0.0
        )
        cards_due = await self.flashcard_repo.list_due_today(user_id)

        trend = []
        for t in topics[:10]:
            trend.append({"topic": t.topic, "mastery": t.mastery_score})

        return DashboardResponse(
            mastery_trend=trend,
            retention_rate=avg_mastery,  # simplified — retention = avg mastery
            avg_quiz_score=avg_quiz_score,
            total_flashcards_studied=len(cards_due),
        )


# ======================================================================
# Homework (session CRUD, stub "answer")
# ======================================================================
class HomeworkService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = HomeworkRepository(db)

    async def start(self, *, user_id: int, body: HomeworkStartRequest) -> dict:
        session = await self.repo.create(
            user_id=user_id,
            conversation_id=uuid.uuid4().hex,
            problem_text=body.problem_text,
            subject=body.subject,
        )
        return {
            "conversation_id": session.conversation_id,
            "steps": [
                {"label": "Step 1", "content": "Identify the knowns and unknowns from the problem statement."},
                {"label": "Step 2", "content": "Select the appropriate formula or approach."},
                {"label": "Step 3", "content": "Plug in values and compute intermediate result."},
            ],
            "final_answer": "Placeholder — replace with real agent output in a later step.",
            "confidence": 0.5,
            "disclaimer": "AI-generated content may be inaccurate.",
        }

    async def get(self, *, user_id: int, conversation_id: str):
        session = await self.repo.get_by_conversation(conversation_id, user_id=user_id)
        if not session:
            raise not_found("Homework session", error_code="HW_NOT_FOUND")
        return session

    async def list(
        self, *, user_id: int, page: int = 1, page_size: int = 20
    ):
        items, total = await self.repo.list_for_user(user_id, page=page, page_size=page_size)
        return paginate(items, total, page, page_size)

    async def follow_up(self, *, user_id: int, conversation_id: str, message: str) -> dict:
        session = await self.repo.get_by_conversation(conversation_id, user_id=user_id)
        if not session:
            raise not_found("Homework session", error_code="HW_NOT_FOUND")
        return {
            "conversation_id": conversation_id,
            "response": f"Stub response to '{message[:80]}': see Step 4 — this will call the real tutor agent.",
            "confidence": 0.4,
        }


# ======================================================================
# Agent (stub — records log, returns deterministic greeting)
# ======================================================================
class AgentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        from app.repositories.resource_repositories import AgentLogRepository
        self.log_repo = AgentLogRepository(db)

    async def list_skills(self):
        return [
            {"name": "homework_helper", "description": "Step-by-step homework explanations.", "triggers": ["homework", "solve", "problem"]},
            {"name": "ai_notes", "description": "Generate structured study notes from documents.", "triggers": ["notes", "summarize", "outline"]},
            {"name": "flashcards", "description": "Generate flashcards from notes or documents.", "triggers": ["flashcard", "flashcards"]},
            {"name": "test_prep", "description": "Generate and grade practice quizzes.", "triggers": ["quiz", "test", "exam"]},
            {"name": "study_planner", "description": "Build a daily study plan from exam dates.", "triggers": ["plan", "schedule", "study"]},
            {"name": "ai_tutor", "description": "Open-ended conversational tutoring.", "triggers": ["tutor", "explain", "chat"]},
        ]

    async def invoke(self, *, user_id: int, skill_name: str, skill_input: dict) -> dict:
        skills = [s["name"] for s in await self.list_skills()]
        if skill_name not in skills:
            raise bad_request(f"Unknown skill '{skill_name}'. Available: {skills}", error_code="AGENT_SKILL_UNKNOWN")

        import time
        start = time.perf_counter()
        try:
            response = {"status": "stub", "skill_name": skill_name, "skill_input": skill_input}
            await self.log_repo.record(
                user_id=user_id,
                intent="invoke",
                skill_name=skill_name,
                status="success",
                duration_ms=int((time.perf_counter() - start) * 1000),
                final_response_json=json.dumps(response),
            )
            return response
        except Exception as exc:
            await self.log_repo.record(
                user_id=user_id,
                intent="invoke",
                skill_name=skill_name,
                status="error",
                duration_ms=int((time.perf_counter() - start) * 1000),
                error_message=str(exc)[:2000],
            )
            raise

    async def tutor(self, *, user_id: int, message: str, conversation_id: str | None = None) -> dict:
        import time
        start = time.perf_counter()
        response = (
            f"Stub tutor response to '{message[:80]}'. "
            "This is a placeholder; the real tutor skill will replace this in Step 4."
        )
        await self.log_repo.record(
            user_id=user_id,
            intent="tutor",
            skill_name="ai_tutor",
            status="success",
            duration_ms=int((time.perf_counter() - start) * 1000),
            final_response_json=json.dumps({"response": response}),
        )
        return {
            "response": response,
            "follow_up_question": "Want to work through an example?",
            "cited_sources": [],
            "conversation_id": conversation_id or uuid.uuid4().hex,
        }


# ======================================================================
# Agent logs
# ======================================================================
class AgentLogService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        from app.repositories.resource_repositories import AgentLogRepository
        self.repo = AgentLogRepository(db)

    async def list(
        self,
        *,
        user_id: int,
        skill_name: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        items, total = await self.repo.list_for_user(
            user_id, skill_name=skill_name, status=status, page=page, page_size=page_size
        )
        from app.schemas.resource import AgentLogResponse
        return paginate([AgentLogResponse.model_validate(l) for l in items], total, page, page_size)

    async def get(self, *, user_id: int, log_id: int):
        from app.schemas.resource import AgentLogDetailResponse
        log = await self.repo.get_by_id(log_id, user_id)
        if not log:
            raise not_found("Agent log", error_code="AGENT_LOG_NOT_FOUND")
        return AgentLogDetailResponse.model_validate(log)
