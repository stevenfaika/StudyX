"""Generic repositories for flashcards, quizzes, planner, progress, logs.

Each module is intentionally flat — no heavy inheritance tree, just straightforward async SQLAlchemy calls.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    AgentExecutionLog,
    Flashcard,
    FlashcardSet,
    HomeworkSession,
    LearningProgress,
    Note,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    StudyPlan,
    StudyTask,
)


# ======================================================================
# Notes
# ======================================================================
class NotesRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        user_id: int,
        title: str,
        content: str,
        style: str = "concise",
        source_document_id: int | None = None,
        key_terms: str = "",
        topic_tags: str = "",
    ) -> Note:
        note = Note(
            user_id=user_id,
            title=title,
            content=content,
            style=style,
            source_document_id=source_document_id,
            key_terms=key_terms,
            topic_tags=topic_tags,
        )
        self.db.add(note)
        await self.db.flush()
        return note

    async def list_for_user(
        self,
        user_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Note], int]:
        base = select(Note).where(Note.user_id == user_id)
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one() or 0
        stmt = base.order_by(Note.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_id(self, note_id: int, user_id: int | None = None) -> Note | None:
        stmt = select(Note).where(Note.id == note_id)
        if user_id is not None:
            stmt = stmt.where(Note.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, note: Note, **fields: Any) -> Note:
        for key, value in fields.items():
            setattr(note, key, value)
        return note

    async def delete(self, note: Note) -> None:
        await self.db.delete(note)


# ======================================================================
# Flashcards
# ======================================================================
class FlashcardRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_set(
        self,
        *,
        user_id: int,
        title: str,
        source_document_id: int | None = None,
        source_notes_id: int | None = None,
    ) -> FlashcardSet:
        fc_set = FlashcardSet(
            user_id=user_id,
            title=title,
            source_document_id=source_document_id,
            source_notes_id=source_notes_id,
        )
        self.db.add(fc_set)
        await self.db.flush()
        return fc_set

    async def list_sets(
        self,
        user_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[FlashcardSet], int]:
        base = select(FlashcardSet).where(FlashcardSet.user_id == user_id)
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one() or 0
        stmt = (
            base.options(selectinload(FlashcardSet.flashcards))
            .order_by(FlashcardSet.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def get_set_with_cards(self, set_id: int, user_id: int) -> FlashcardSet | None:
        stmt = (
            select(FlashcardSet)
            .where(FlashcardSet.id == set_id, FlashcardSet.user_id == user_id)
            .options(selectinload(FlashcardSet.flashcards))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_card(
        self,
        *,
        user_id: int,
        flashcard_set_id: int,
        card_type: str,
        front_text: str,
        back_text: str,
        next_review_date: datetime,
    ) -> Flashcard:
        card = Flashcard(
            user_id=user_id,
            flashcard_set_id=flashcard_set_id,
            card_type=card_type,
            front_text=front_text,
            back_text=back_text,
            box=1,
            next_review_date=next_review_date,
        )
        self.db.add(card)
        await self.db.flush()
        return card

    async def get_card(self, card_id: int, user_id: int) -> Flashcard | None:
        stmt = select(Flashcard).where(Flashcard.id == card_id, Flashcard.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_due_today(self, user_id: int, today: datetime | None = None) -> list[Flashcard]:
        from datetime import date as date_type
        today_date = (today or datetime.now(timezone.utc)).date()
        stmt = select(Flashcard).where(
            Flashcard.user_id == user_id,
            Flashcard.next_review_date <= today_date,
        ).order_by(Flashcard.box)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update_card(self, card: Flashcard, **fields: Any) -> Flashcard:
        for key, value in fields.items():
            if value is not None:
                setattr(card, key, value)
        return card

    async def delete_card(self, card: Flashcard) -> None:
        await self.db.delete(card)

    async def delete_set(self, fc_set: FlashcardSet) -> None:
        await self.db.delete(fc_set)


# ======================================================================
# Quizzes
# ======================================================================
class QuizRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_quiz(
        self,
        *,
        user_id: int,
        title: str,
        difficulty: str,
        question_count: int,
        source_document_ids: str = "[]",
    ) -> Quiz:
        quiz = Quiz(
            user_id=user_id,
            title=title,
            difficulty=difficulty,
            question_count=question_count,
            source_document_ids=source_document_ids,
        )
        self.db.add(quiz)
        await self.db.flush()
        return quiz

    async def add_question(
        self,
        quiz_id: int,
        *,
        question_index: int,
        question_type: str,
        prompt: str,
        correct_answer: str,
        explainer: str,
        options: str | None = None,
        topic_tag: str | None = None,
    ) -> QuizQuestion:
        q = QuizQuestion(
            quiz_id=quiz_id,
            question_index=question_index,
            question_type=question_type,
            prompt=prompt,
            correct_answer=correct_answer,
            explainer=explainer,
            options=options,
            topic_tag=topic_tag,
        )
        self.db.add(q)
        await self.db.flush()
        return q

    async def get_quiz_with_questions(self, quiz_id: int, user_id: int) -> Quiz | None:
        stmt = (
            select(Quiz)
            .where(Quiz.id == quiz_id, Quiz.user_id == user_id)
            .options(selectinload(Quiz.questions))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Quiz], int]:
        base = select(Quiz).where(Quiz.user_id == user_id)
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one() or 0
        stmt = base.order_by(Quiz.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def record_attempt(
        self,
        *,
        user_id: int,
        quiz_id: int,
        score_percentage: float,
        answers_json: str,
        duration_seconds: int | None = None,
    ) -> QuizAttempt:
        attempt = QuizAttempt(
            user_id=user_id,
            quiz_id=quiz_id,
            score_percentage=score_percentage,
            answers_json=answers_json,
            duration_seconds=duration_seconds,
        )
        self.db.add(attempt)
        await self.db.flush()
        return attempt

    async def list_attempts(
        self,
        user_id: int,
        *,
        quiz_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[QuizAttempt], int]:
        base = select(QuizAttempt).where(QuizAttempt.user_id == user_id)
        if quiz_id is not None:
            base = base.where(QuizAttempt.quiz_id == quiz_id)
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one() or 0
        stmt = base.order_by(QuizAttempt.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total


# ======================================================================
# Planner
# ======================================================================
class PlannerRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def upsert_plan(
        self,
        *,
        user_id: int,
        exam_date: datetime,
        course_name: str,
        difficulty: int,
    ) -> StudyPlan:
        """Create or update the plan for a (user, exam_date, course_name) key."""
        stmt = select(StudyPlan).where(
            StudyPlan.user_id == user_id,
            StudyPlan.exam_date == exam_date,
            StudyPlan.course_name == course_name,
        )
        result = await self.db.execute(stmt)
        plan = result.scalar_one_or_none()
        if plan:
            plan.difficulty = difficulty
            plan.is_active = True
        else:
            plan = StudyPlan(
                user_id=user_id,
                exam_date=exam_date,
                course_name=course_name,
                difficulty=difficulty,
            )
            self.db.add(plan)
            await self.db.flush()
        return plan

    async def deactivate_old_plans(self, user_id: int, keep_ids: list[int]) -> None:
        from sqlalchemy import update
        stmt = (
            update(StudyPlan)
            .where(StudyPlan.user_id == user_id, StudyPlan.is_active.is_(True))
            .where(StudyPlan.id.notin_(keep_ids) if keep_ids else True.__class__(True))
            .values(is_active=False)
        )
        await self.db.execute(stmt)

    async def add_task(
        self,
        *,
        user_id: int,
        study_plan_id: int,
        task_date: datetime,
        task_type: str,
        title: str,
        duration_minutes: int = 30,
        target_id: int | None = None,
    ) -> StudyTask:
        task = StudyTask(
            user_id=user_id,
            study_plan_id=study_plan_id,
            task_date=task_date,
            task_type=task_type,
            target_id=target_id,
            title=title,
            duration_minutes=duration_minutes,
        )
        self.db.add(task)
        await self.db.flush()
        return task

    async def list_active_plans(self, user_id: int) -> list[StudyPlan]:
        stmt = (
            select(StudyPlan)
            .where(StudyPlan.user_id == user_id, StudyPlan.is_active.is_(True))
            .order_by(StudyPlan.exam_date)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_tasks_for_date(self, user_id: int, task_date: datetime) -> list[StudyTask]:
        stmt = (
            select(StudyTask)
            .where(StudyTask.user_id == user_id, StudyTask.task_date == task_date)
            .order_by(StudyTask.duration_minutes)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_tasks_for_user(
        self,
        user_id: int,
        *,
        plan_id: int | None = None,
        limit: int = 500,
    ) -> list[StudyTask]:
        stmt = select(StudyTask).where(StudyTask.user_id == user_id)
        if plan_id is not None:
            stmt = stmt.where(StudyTask.study_plan_id == plan_id)
        stmt = stmt.order_by(StudyTask.task_date).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_task(self, task_id: int, user_id: int) -> StudyTask | None:
        stmt = select(StudyTask).where(StudyTask.id == task_id, StudyTask.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_task(self, task: StudyTask) -> None:
        await self.db.delete(task)

    async def update_task_status(self, task: StudyTask, status: str) -> StudyTask:
        task.status = status
        if status == "completed":
            task.completed_at = datetime.now(timezone.utc)
        return task

    async def delete_plan_tasks(self, plan_id: int) -> None:
        from sqlalchemy import delete
        await self.db.execute(delete(StudyTask).where(StudyTask.study_plan_id == plan_id))


# ======================================================================
# Progress
# ======================================================================
class ProgressRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_or_create(self, *, user_id: int, topic: str) -> LearningProgress:
        stmt = select(LearningProgress).where(
            LearningProgress.user_id == user_id,
            LearningProgress.topic == topic,
        )
        result = await self.db.execute(stmt)
        lp = result.scalar_one_or_none()
        if not lp:
            lp = LearningProgress(user_id=user_id, topic=topic)
            self.db.add(lp)
            await self.db.flush()
        return lp

    async def update_mastery(self, lp: LearningProgress, delta: float, *, quiz_signal: bool = False, flashcard_signal: bool = False) -> LearningProgress:
        lp.mastery_score = max(0.0, min(100.0, lp.mastery_score + delta))
        lp.last_signal_at = datetime.now(timezone.utc)
        lp.updated_at = lp.last_signal_at
        if quiz_signal:
            lp.total_quizzes_taken += 1
        if flashcard_signal:
            lp.total_flashcard_reviews += 1
        return lp

    async def list_for_user(self, user_id: int) -> list[LearningProgress]:
        stmt = select(LearningProgress).where(LearningProgress.user_id == user_id).order_by(
            LearningProgress.mastery_score.desc()
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


# ======================================================================
# Homework
# ======================================================================
class HomeworkRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        user_id: int,
        conversation_id: str,
        problem_text: str,
        subject: str | None = None,
    ) -> HomeworkSession:
        session = HomeworkSession(
            user_id=user_id,
            conversation_id=conversation_id,
            problem_text=problem_text,
            subject=subject,
            status="in_progress",
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def get_by_conversation(self, conversation_id: str, user_id: int | None = None) -> HomeworkSession | None:
        stmt = select(HomeworkSession).where(HomeworkSession.conversation_id == conversation_id)
        if user_id is not None:
            stmt = stmt.where(HomeworkSession.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: int, *, page: int = 1, page_size: int = 20) -> tuple[list[HomeworkSession], int]:
        base = select(HomeworkSession).where(HomeworkSession.user_id == user_id)
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one() or 0
        stmt = base.order_by(HomeworkSession.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total


# ======================================================================
# Agent execution logs
# ======================================================================
class AgentLogRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def record(
        self,
        *,
        user_id: int,
        intent: str,
        skill_name: str | None = None,
        status: str = "success",
        duration_ms: int = 0,
        error_message: str | None = None,
        prompt_sent: str | None = None,
        raw_llm_output: str | None = None,
        final_response_json: str | None = None,
        llm_provider: str = "mock",
        llm_model: str | None = None,
        prompt_version: str | None = None,
    ) -> AgentExecutionLog:
        log = AgentExecutionLog(
            user_id=user_id,
            intent=intent,
            skill_name=skill_name,
            status=status,
            duration_ms=duration_ms,
            error_message=error_message,
            prompt_sent=prompt_sent[:4000] if prompt_sent else None,
            raw_llm_output=raw_llm_output,
            final_response_json=final_response_json,
            llm_provider=llm_provider,
            llm_model=llm_model,
            prompt_version=prompt_version,
        )
        self.db.add(log)
        await self.db.flush()
        return log

    async def list_for_user(
        self,
        user_id: int,
        *,
        skill_name: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AgentExecutionLog], int]:
        base = select(AgentExecutionLog).where(AgentExecutionLog.user_id == user_id)
        if skill_name:
            base = base.where(AgentExecutionLog.skill_name == skill_name)
        if status:
            base = base.where(AgentExecutionLog.status == status)
        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one() or 0
        stmt = base.order_by(AgentExecutionLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_id(self, log_id: int, user_id: int) -> AgentExecutionLog | None:
        stmt = select(AgentExecutionLog).where(AgentExecutionLog.id == log_id, AgentExecutionLog.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
