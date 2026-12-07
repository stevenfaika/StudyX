"""Auth, user, document, homework, notes, flashcard, quiz, planner, progress, agent schemas."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import _orm_config


# ======================================================================
# Auth / Users
# ======================================================================
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    display_name: str | None = Field(default=None, max_length=100)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = _orm_config()
    id: int
    email: EmailStr
    display_name: str
    is_active: bool
    created_at: datetime


class UserProfileUpdateRequest(BaseModel):
    daily_study_hours: int | None = Field(default=None, ge=1, le=16)
    academic_level: str | None = Field(default=None, max_length=30)
    display_name: str | None = Field(default=None, max_length=100)


class UserProfileResponse(BaseModel):
    model_config = _orm_config()
    id: int
    user_id: int
    daily_study_hours: int
    academic_level: str
    created_at: datetime
    updated_at: datetime | None = None
    user: UserResponse | None = None


# ======================================================================
# Documents
# ======================================================================
class DocumentResponse(BaseModel):
    model_config = _orm_config()
    id: int
    user_id: int
    filename: str
    course_tag: str
    topic_tags: str
    file_size_bytes: int
    mime_type: str
    word_count: int
    created_at: datetime


class DocumentChunkResponse(BaseModel):
    model_config = _orm_config()
    id: int
    document_id: int
    chunk_index: int
    content: str


class DocumentDetailResponse(DocumentResponse):
    chunks: list[DocumentChunkResponse] = []


class DocumentUpdateRequest(BaseModel):
    course_tag: str | None = Field(default=None, max_length=100)
    topic_tags: str | None = None


# ======================================================================
# Homework
# ======================================================================
class HomeworkStartRequest(BaseModel):
    problem_text: str = Field(..., min_length=3, max_length=5000)
    subject: str | None = Field(default=None, max_length=100)


class HomeworkFollowUpRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    focus_step: int | None = Field(default=None, ge=0)


class HomeworkSessionResponse(BaseModel):
    model_config = _orm_config()
    id: int
    conversation_id: str
    problem_text: str
    subject: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime | None = None


# ======================================================================
# Notes
# ======================================================================
class NotesGenerateRequest(BaseModel):
    source_document_id: int | None = None
    source_text: str | None = Field(default=None, max_length=20000)
    style: str = Field(default="concise", pattern="^(concise|detailed|exam_focused)$")


class NotesResponse(BaseModel):
    model_config = _orm_config()
    id: int
    title: str
    style: str
    content: str
    key_terms: str
    topic_tags: str
    is_edited: bool
    source_document_id: int | None = None
    created_at: datetime
    updated_at: datetime | None = None


class NotesUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    content: str | None = None
    key_terms: str | None = None
    topic_tags: str | None = None


# ======================================================================
# Flashcards
# ======================================================================
class FlashcardGenerateRequest(BaseModel):
    source_document_id: int | None = None
    source_notes_id: int | None = None
    count: int = Field(default=10, ge=1, le=50)
    card_types: list[str] = Field(default=["QA", "cloze"])


class FlashcardSetResponse(BaseModel):
    model_config = _orm_config()
    id: int
    title: str
    source_document_id: int | None = None
    source_notes_id: int | None = None
    created_at: datetime
    card_count: int = 0


class FlashcardResponse(BaseModel):
    model_config = _orm_config()
    id: int
    card_type: str
    front_text: str
    back_text: str
    box: int
    next_review_date: date
    last_reviewed: datetime | None = None


class FlashcardSetDetailResponse(FlashcardSetResponse):
    flashcards: list[FlashcardResponse] = []


class FlashcardReviewRequest(BaseModel):
    remembered: bool


class FlashcardUpdateRequest(BaseModel):
    front_text: str | None = Field(default=None, min_length=1, max_length=2000)
    back_text: str | None = Field(default=None, min_length=1, max_length=4000)
    card_type: str | None = Field(default=None, pattern="^(QA|cloze)$")


# ======================================================================
# Quizzes
# ======================================================================
class QuizGenerateRequest(BaseModel):
    source_document_ids: list[int] = Field(default_factory=list)
    num_questions: int = Field(default=5, ge=1, le=50)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    question_types: list[str] = Field(default=["multiple_choice"])


class QuizResponse(BaseModel):
    model_config = _orm_config()
    id: int
    title: str
    difficulty: str
    question_count: int
    created_at: datetime


class QuizQuestionResponse(BaseModel):
    model_config = _orm_config()
    id: int
    question_index: int
    question_type: str
    prompt: str
    options: str | None = None
    correct_answer: str
    explainer: str
    topic_tag: str | None = None


class QuizDetailResponse(QuizResponse):
    questions: list[QuizQuestionResponse] = []


class QuizAttemptRequest(BaseModel):
    answers: dict[int, str | list[str]] = Field(..., description="question_index → student answer")
    duration_seconds: int | None = None


class PerQuestionResult(BaseModel):
    question_index: int
    question_type: str
    correct: bool
    student_answer: str | list[str]
    correct_answer: str
    explainer: str


class QuizAttemptResponse(BaseModel):
    model_config = _orm_config()
    id: int
    score_percentage: float
    duration_seconds: int | None = None
    answers_json: str
    created_at: datetime
    per_question_results: list[PerQuestionResult] = []


# ======================================================================
# Study Planner
# ======================================================================
class ExamCreate(BaseModel):
    exam_date: date
    course_name: str = Field(..., max_length=100)
    difficulty: int = Field(..., ge=1, le=5)


class ExamsUpsertRequest(BaseModel):
    exams: list[ExamCreate]


class StudyPlanResponse(BaseModel):
    model_config = _orm_config()
    id: int
    exam_date: date
    course_name: str
    difficulty: int
    rationale: str | None = None
    is_active: bool
    created_at: datetime


class StudyTaskResponse(BaseModel):
    model_config = _orm_config()
    id: int
    task_date: date
    task_type: str
    target_id: int | None = None
    title: str
    duration_minutes: int
    status: str
    completed_at: datetime | None = None


class TaskUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(pending|completed|skipped)$")


# ======================================================================
# Progress
# ======================================================================
class LearningProgressResponse(BaseModel):
    model_config = _orm_config()
    id: int
    topic: str
    mastery_score: float
    total_quizzes_taken: int
    total_flashcard_reviews: int
    last_signal_at: datetime | None = None


class DashboardResponse(BaseModel):
    mastery_trend: list[dict[str, Any]] = Field(default_factory=list)
    retention_rate: float = 0.0
    avg_quiz_score: float = 0.0
    total_flashcards_studied: int = 0


# ======================================================================
# Agent (invocation stub for future)
# ======================================================================
class AgentSkillDescriptor(BaseModel):
    name: str
    description: str
    triggers: list[str] = []


class AgentInvokeRequest(BaseModel):
    skill_name: str = Field(..., max_length=50)
    skill_input: dict[str, Any] = Field(default_factory=dict)


class AgentLogResponse(BaseModel):
    model_config = _orm_config()
    id: int
    intent: str
    skill_name: str | None = None
    llm_provider: str
    status: str
    duration_ms: int
    created_at: datetime


class AgentLogDetailResponse(AgentLogResponse):
    prompt_sent: str | None = None
    raw_llm_output: str | None = None
    final_response_json: str | None = None
    error_message: str | None = None
    prompt_version: str | None = None
    llm_model: str | None = None
