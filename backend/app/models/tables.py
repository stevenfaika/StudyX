"""All StudyX ORM models defined together for easy import.

Each table documented in docs/architecture/database-design.md has a
corresponding SQLAlchemy model below. Relationships use lazy="selectin"
or lazy="raise" to make async behavior explicit.
"""
from __future__ import annotations

from datetime import datetime, date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, TimestampUpdateMixin

if TYPE_CHECKING:
    # Import-time cycle avoidance: forward refs only.
    pass


# ======================================================================
# 1. users
# ======================================================================
class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False, default="Student")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships (1:1 and 1:N).
    profile: Mapped["UserProfile | None"] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    documents: Mapped[list["StudyDocument"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    homework_sessions: Mapped[list["HomeworkSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    notes: Mapped[list["Note"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    flashcard_sets: Mapped[list["FlashcardSet"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    flashcards: Mapped[list["Flashcard"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    quizzes: Mapped[list["Quiz"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    quiz_attempts: Mapped[list["QuizAttempt"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    study_plans: Mapped[list["StudyPlan"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    study_tasks: Mapped[list["StudyTask"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    learning_progress: Mapped[list["LearningProgress"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    agent_memories: Mapped[list["AgentMemory"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    agent_execution_logs: Mapped[list["AgentExecutionLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")


# ======================================================================
# 2. user_profiles
# ======================================================================
class UserProfile(Base, TimestampUpdateMixin):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    daily_study_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    academic_level: Mapped[str] = mapped_column(String(30), nullable=False, default="undergraduate")
    # Step 9: personalization consent. When false, stored memories are never
    # injected into agent prompts (they remain visible to the student).
    personalization_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("1")
    )

    user: Mapped["User"] = relationship(back_populates="profile")


# ======================================================================
# 3. study_documents
# ======================================================================
class StudyDocument(Base, TimestampMixin):
    __tablename__ = "study_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(50), nullable=False)
    course_tag: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    topic_tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    __table_args__ = (
        Index("ix_study_documents_user_course", "user_id", "course_tag"),
    )

    user: Mapped["User"] = relationship(back_populates="documents")
    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")
    notes: Mapped[list["Note"]] = relationship(back_populates="source_document", foreign_keys="[Note.source_document_id]")
    flashcard_sets: Mapped[list["FlashcardSet"]] = relationship(back_populates="source_document", foreign_keys="[FlashcardSet.source_document_id]")


# ======================================================================
# 4. document_chunks
# ======================================================================
class DocumentChunk(Base, TimestampMixin):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("study_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        Index("ix_document_chunks_document_index", "document_id", "chunk_index"),
    )

    document: Mapped["StudyDocument"] = relationship(back_populates="chunks")


# ======================================================================
# 5. homework_sessions
# ======================================================================
class HomeworkSession(Base, TimestampUpdateMixin):
    __tablename__ = "homework_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject: Mapped[str | None] = mapped_column(String(100), nullable=True)
    problem_text: Mapped[str] = mapped_column(Text, nullable=False)
    conversation_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")  # in_progress/completed/abandoned

    user: Mapped["User"] = relationship(back_populates="homework_sessions")


# ======================================================================
# 6. notes
# ======================================================================
class Note(Base, TimestampUpdateMixin):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("study_documents.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    style: Mapped[str] = mapped_column(String(30), nullable=False, default="concise")  # concise/detailed/exam_focused
    content: Mapped[str] = mapped_column(Text, nullable=False)
    key_terms: Mapped[str] = mapped_column(Text, nullable=False, default="")
    topic_tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    user: Mapped["User"] = relationship(back_populates="notes")
    source_document: Mapped["StudyDocument | None"] = relationship(back_populates="notes", foreign_keys=[source_document_id])
    flashcard_sets: Mapped[list["FlashcardSet"]] = relationship(back_populates="source_notes")


# ======================================================================
# 7. flashcard_sets
# ======================================================================
class FlashcardSet(Base, TimestampMixin):
    __tablename__ = "flashcard_sets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("study_documents.id", ondelete="SET NULL"), nullable=True)
    source_notes_id: Mapped[int | None] = mapped_column(ForeignKey("notes.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    user: Mapped["User"] = relationship(back_populates="flashcard_sets")
    source_document: Mapped["StudyDocument | None"] = relationship(back_populates="flashcard_sets", foreign_keys=[source_document_id])
    source_notes: Mapped["Note | None"] = relationship(back_populates="flashcard_sets")
    flashcards: Mapped[list["Flashcard"]] = relationship(back_populates="flashcard_set", cascade="all, delete-orphan")


# ======================================================================
# 8. flashcards
# ======================================================================
class Flashcard(Base, TimestampMixin):
    __tablename__ = "flashcards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    flashcard_set_id: Mapped[int] = mapped_column(ForeignKey("flashcard_sets.id", ondelete="CASCADE"), nullable=False, index=True)
    card_type: Mapped[str] = mapped_column(String(10), nullable=False, default="QA")  # QA / cloze
    front_text: Mapped[str] = mapped_column(Text, nullable=False)
    back_text: Mapped[str] = mapped_column(Text, nullable=False)
    box: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_reviewed: Mapped[datetime | None] = mapped_column(nullable=True)
    next_review_date: Mapped[date] = mapped_column(Date, nullable=False)

    __table_args__ = (
        Index("ix_flashcards_user_next_review", "user_id", "next_review_date"),
    )

    user: Mapped["User"] = relationship(back_populates="flashcards")
    flashcard_set: Mapped["FlashcardSet"] = relationship(back_populates="flashcards")


# ======================================================================
# 9. quizzes
# ======================================================================
class Quiz(Base, TimestampMixin):
    __tablename__ = "quizzes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False, default="medium")  # easy/medium/hard
    question_count: Mapped[int] = mapped_column(Integer, nullable=False)
    source_document_ids: Mapped[str] = mapped_column(Text, nullable=False, default="[]")  # JSON array as text

    user: Mapped["User"] = relationship(back_populates="quizzes")
    questions: Mapped[list["QuizQuestion"]] = relationship(back_populates="quiz", cascade="all, delete-orphan")
    attempts: Mapped[list["QuizAttempt"]] = relationship(back_populates="quiz", cascade="all, delete-orphan")


# ======================================================================
# 10. quiz_questions
# ======================================================================
class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    question_index: Mapped[int] = mapped_column(Integer, nullable=False)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False)  # multiple_choice/true_false/short_answer
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array as text
    correct_answer: Mapped[str] = mapped_column(Text, nullable=False)
    explainer: Mapped[str] = mapped_column(Text, nullable=False)
    topic_tag: Mapped[str | None] = mapped_column(String(100), nullable=True)

    quiz: Mapped["Quiz"] = relationship(back_populates="questions")


# ======================================================================
# 11. quiz_attempts
# ======================================================================
class QuizAttempt(Base, TimestampMixin):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    score_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    answers_json: Mapped[str] = mapped_column(Text, nullable=False)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    user: Mapped["User"] = relationship(back_populates="quiz_attempts")
    quiz: Mapped["Quiz"] = relationship(back_populates="attempts")


# ======================================================================
# 12. study_plans
# ======================================================================
class StudyPlan(Base, TimestampUpdateMixin):
    __tablename__ = "study_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exam_date: Mapped[date] = mapped_column(Date, nullable=False)
    course_name: Mapped[str] = mapped_column(String(100), nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint("difficulty BETWEEN 1 AND 5", name="ck_study_plans_difficulty"),
    )

    user: Mapped["User"] = relationship(back_populates="study_plans")
    tasks: Mapped[list["StudyTask"]] = relationship(back_populates="study_plan", cascade="all, delete-orphan")


# ======================================================================
# 13. study_tasks
# ======================================================================
class StudyTask(Base, TimestampMixin):
    __tablename__ = "study_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    study_plan_id: Mapped[int] = mapped_column(ForeignKey("study_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    task_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    task_type: Mapped[str] = mapped_column(String(30), nullable=False)  # read_document/do_flashcards/take_quiz/review_notes
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")  # pending/completed/skipped
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    __table_args__ = (
        Index("ix_study_tasks_user_date", "user_id", "task_date"),
    )

    user: Mapped["User"] = relationship(back_populates="study_tasks")
    study_plan: Mapped["StudyPlan"] = relationship(back_populates="tasks")


# ======================================================================
# 14. learning_progress
# ======================================================================
class LearningProgress(Base):
    __tablename__ = "learning_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(100), nullable=False)
    mastery_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_quizzes_taken: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_flashcard_reviews: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_signal_at: Mapped[datetime | None] = mapped_column(nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "topic", name="uq_learning_progress_user_topic"),
        CheckConstraint("mastery_score BETWEEN 0 AND 100", name="ck_learning_progress_mastery"),
    )

    user: Mapped["User"] = relationship(back_populates="learning_progress")


# ======================================================================
# 15. agent_memories
# ======================================================================
class AgentMemory(Base, TimestampUpdateMixin):
    __tablename__ = "agent_memories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    # Step 9 memory type: profile / learning_preference / academic_context /
    # interaction / progress. `category` is kept as the origin tag written by
    # older code paths (agent_turn, insight, ...).
    category: Mapped[str] = mapped_column(String(30), nullable=False, default="interaction")
    memory_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="interaction", server_default="interaction"
    )
    subject: Mapped[str] = mapped_column(String(100), nullable=False, default="", server_default="")
    source: Mapped[str] = mapped_column(String(30), nullable=False, default="manual", server_default="manual")
    source_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    source_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    topic_tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    importance: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("1"))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_agent_memories_user_type", "user_id", "memory_type", "enabled"),
        Index("ix_agent_memories_user_updated", "user_id", "updated_at"),
    )

    user: Mapped["User"] = relationship(back_populates="agent_memories")


# ======================================================================
# 16. agent_execution_logs
# ======================================================================
class AgentExecutionLog(Base, TimestampMixin):
    __tablename__ = "agent_execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    intent: Mapped[str] = mapped_column(String(50), nullable=False)
    skill_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    prompt_sent: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(30), nullable=False, default="mock")
    llm_model: Mapped[str | None] = mapped_column(String(50), nullable=True)
    raw_llm_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    final_response_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # success/error/fallback
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        Index("ix_agent_execution_logs_user_created", "user_id", "created_at"),
    )

    user: Mapped["User"] = relationship(back_populates="agent_execution_logs")
