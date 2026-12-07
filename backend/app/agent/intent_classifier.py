"""Intent classification for StudyX.

This step ships a **deterministic, rule-based** classifier. It is NOT an LLM
and must never be described as one. The `BaseIntentClassifier` interface lets
an LLM-backed classifier replace it later without touching the orchestrator.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


# Canonical intent identifiers used across the agent layer.
class Intents:
    HOMEWORK_HELP = "homework_help"
    GENERATE_NOTES = "generate_notes"
    GENERATE_FLASHCARDS = "generate_flashcards"
    TEST_PREPARATION = "test_preparation"
    TUTOR_QUESTION = "tutor_question"
    CREATE_STUDY_PLAN = "create_study_plan"
    ANALYZE_PROGRESS = "analyze_progress"
    DOCUMENT_QUESTION = "document_question"
    GENERAL_QUESTION = "general_question"

    ALL: tuple[str, ...] = (
        HOMEWORK_HELP,
        GENERATE_NOTES,
        GENERATE_FLASHCARDS,
        TEST_PREPARATION,
        TUTOR_QUESTION,
        CREATE_STUDY_PLAN,
        ANALYZE_PROGRESS,
        DOCUMENT_QUESTION,
        GENERAL_QUESTION,
    )


@dataclass
class IntentResult:
    intent: str
    confidence: float
    matched_keywords: list[str] = field(default_factory=list)
    classifier: str = "rule_based"


class BaseIntentClassifier(ABC):
    """Interface for intent classifiers (rule-based now, LLM later)."""

    @abstractmethod
    def classify(self, message: str) -> IntentResult:
        raise NotImplementedError


# Ordered rules — earlier rules win when keywords overlap.
# Tuples are (intent, keywords, weight_per_keyword).
_DEFAULT_RULES: list[tuple[str, tuple[str, ...], float]] = [
    (Intents.CREATE_STUDY_PLAN, ("study plan", "study schedule", "plan my study", "schedule my", "timetable", "plan my exam", "daily plan"), 0.30),
    (Intents.GENERATE_FLASHCARDS, ("flashcard", "flash card", "review cards", "active recall", "cloze"), 0.35),
    (Intents.GENERATE_NOTES, ("generate notes", "make notes", "summarize", "summarise", "summary", "outline", "key points", "study notes"), 0.30),
    (Intents.TEST_PREPARATION, ("quiz", "practice test", "mock exam", "test prep", "test preparation", "practice exam", "exam questions", "test me"), 0.30),
    (Intents.ANALYZE_PROGRESS, ("my progress", "mastery", "how am i doing", "weak topic", "weak areas", "analytics", "performance trend"), 0.30),
    (Intents.HOMEWORK_HELP, ("homework", "solve", "derivative", "integral", "equation", "step by step", "stuck on", "calculate"), 0.25),
    (Intents.DOCUMENT_QUESTION, ("my document", "my pdf", "uploaded file", "according to the document", "in my notes file", "that document"), 0.30),
    (Intents.TUTOR_QUESTION, ("explain", "why is", "how does", "teach me", "tutor", "help me understand", "confused", "simpler"), 0.20),
]


class RuleBasedIntentClassifier(BaseIntentClassifier):
    """Deterministic keyword classifier.

    Scores each rule by counting keyword hits and returns the highest-scoring
    intent. When nothing matches, falls back to `general_question` with low
    confidence so the orchestrator can still route to a safe default.
    """

    def __init__(self, rules: list[tuple[str, tuple[str, ...], float]] | None = None) -> None:
        self._rules = rules if rules is not None else list(_DEFAULT_RULES)

    def classify(self, message: str) -> IntentResult:
        text = (message or "").strip().lower()
        if not text:
            return IntentResult(intent=Intents.GENERAL_QUESTION, confidence=0.0)

        best_intent = Intents.GENERAL_QUESTION
        best_score = 0.0
        best_hits: list[str] = []

        for intent, keywords, weight in self._rules:
            hits = [kw for kw in keywords if kw in text]
            if not hits:
                continue
            score = min(0.95, len(hits) * weight)
            if score > best_score:
                best_score = score
                best_intent = intent
                best_hits = hits

        if best_score == 0.0:
            # No rule matched — safe fallback, explicitly low confidence.
            return IntentResult(
                intent=Intents.GENERAL_QUESTION,
                confidence=0.20,
                matched_keywords=[],
            )

        return IntentResult(
            intent=best_intent,
            confidence=round(best_score, 2),
            matched_keywords=best_hits,
        )
