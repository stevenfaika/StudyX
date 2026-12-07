"""QuizGeneratorTool — generates and persists validated practice quizzes."""
from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import Field

from app.agent.context import MemoryItem
from app.agent.exceptions import (
    AgentError,
    AgentValidationError,
    SkillUnavailableError,
)
from app.agent.intent_classifier import Intents
from app.agent.prompt_manager import PromptManager
from app.agent.providers import build_provider_safe
from app.agent.providers.base import LLMProvider
from app.agent.text_utils import keywords, one_line, parse_json_payload, sentences
from app.agent.tool_registry import BaseTool
from app.agent.tools.common import DbToolInput, require_db, require_user_id
from app.repositories.resource_repositories import QuizRepository

_VALID_TYPES = ("multiple_choice", "true_false", "short_answer")
_TYPE_ALIASES = {
    "mcq": "multiple_choice",
    "multiple-choice": "multiple_choice",
    "tf": "true_false",
    "true-false": "true_false",
    "sa": "short_answer",
    "short-answer": "short_answer",
}
_QUIZ_INSTRUCTIONS = (
    "Create a practice quiz. Return ONLY a JSON array of objects with keys "
    '"type", "prompt", "options", "correct_answer", "explanation", "topic". '
    'type must be "multiple_choice", "true_false", or "short_answer". '
    "For multiple_choice provide 4 options and set correct_answer to the "
    "zero-based index of the correct option as a string. "
    'For true_false set correct_answer to "true" or "false" and options to []. '
    "For short_answer put a concise reference answer in correct_answer. "
    "Always include a short explanation. Do not wrap the array in prose."
)
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]{2,}")


class QuizGeneratorInput(DbToolInput):
    action: Literal["generate", "save", "get", "list"] = "generate"
    source_text: str | None = Field(default=None, max_length=20000)
    topic: str | None = Field(default=None, max_length=200)
    count: int = Field(default=5, ge=1, le=20)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question_types: list[str] | None = None
    title: str | None = Field(default=None, max_length=200)
    document_id: int | None = Field(default=None, ge=1)
    quiz_id: int | None = Field(default=None, ge=1)
    questions: list[dict] | None = None


class QuizGeneratorTool(BaseTool):
    name = "quiz_generator"
    description = (
        "Generates multiple-choice, true/false, and short-answer quiz questions "
        "with answers and explanations, and saves them for the authenticated student."
    )
    input_schema = QuizGeneratorInput
    timeout_seconds = 45.0

    def __init__(
        self,
        provider: LLMProvider | None = None,
        prompt_manager: PromptManager | None = None,
    ) -> None:
        self.provider = provider or build_provider_safe()
        self.prompt_manager = prompt_manager or PromptManager()

    async def run(self, payload: QuizGeneratorInput) -> dict:
        db = require_db(payload)
        user_id = require_user_id(payload)
        repo = QuizRepository(db)

        if payload.action == "generate":
            return await self._generate(repo, payload, user_id)
        if payload.action == "save":
            return await self._save(repo, payload, user_id)
        if payload.action == "get":
            return await self._get(repo, payload, user_id)
        return await self._list(repo, user_id)

    # ------------------------------------------------------------------
    async def _generate(self, repo: QuizRepository, payload: QuizGeneratorInput, user_id: int) -> dict:
        source = (payload.source_text or "").strip()
        topic = (payload.topic or "").strip()
        requested = self._normalise_types(payload.question_types)

        metadata: dict = {
            "provider": self.provider.name,
            "difficulty": payload.difficulty,
            "fallback": False,
        }

        if self.provider.name == "mock":
            if len(source) < 80:
                raise SkillUnavailableError(
                    "Quiz generation from a topic alone needs a real LLM provider. "
                    "With the deterministic MockProvider, paste the study material "
                    "(80+ characters) so questions can be extracted from it."
                )
            questions = self._deterministic_questions(
                source, topic, payload.count, requested
            )
            metadata["fallback"] = True
        else:
            if not source and not topic:
                raise SkillUnavailableError(
                    "Please supply study material or a topic for the practice quiz."
                )
            context_items = []
            if source:
                context_items.append(
                    MemoryItem(
                        id=0,
                        category="source_document",
                        content=source[:12000],
                        topic_tags=[],
                        importance=3,
                    )
                )
            instructions = (
                f"{_QUIZ_INSTRUCTIONS}\n"
                f"Write {payload.count} questions at {payload.difficulty} difficulty. "
                f"Use these question types: {', '.join(requested)}. "
                f"Topic: {topic or 'the supplied material'}."
            )
            bundle = self.prompt_manager.build_prompt(
                intent=Intents.TEST_PREPARATION,
                user_message=topic or "Generate a practice quiz from the supplied material.",
                context_items=context_items,
                extra_instructions=instructions,
            )
            response = await self.provider.generate(
                prompt=bundle.user, system=bundle.system, temperature=0.3
            )
            questions = self._parse_questions(
                parse_json_payload(response.text), requested, topic
            )
            if not questions:
                raise AgentError(
                    "The AI response could not be parsed into quiz questions. Please try again."
                )
            questions = questions[: payload.count]
            metadata.update(
                {
                    "prompt_sent": bundle.user,
                    "prompt_version": bundle.version,
                    "raw_llm_output": response.text,
                    "llm_model": response.model,
                    "llm_latency_ms": response.latency_ms,
                }
            )

        if not questions:
            raise SkillUnavailableError(
                "Not enough study material was found to build a quiz. Please provide a longer passage."
            )

        title = (payload.title or topic or "Practice quiz").strip()[:200]
        quiz = await repo.create_quiz(
            user_id=user_id,
            title=title or "Practice quiz",
            difficulty=payload.difficulty,
            question_count=len(questions),
            source_document_ids=json.dumps([payload.document_id] if payload.document_id else []),
        )
        for index, item in enumerate(questions):
            await repo.add_question(
                quiz.id,
                question_index=index,
                question_type=item["question_type"],
                prompt=item["prompt"],
                correct_answer=item["correct_answer"],
                explainer=item["explainer"],
                options=json.dumps(item["options"]) if item["options"] else None,
                topic_tag=item.get("topic_tag"),
            )
        await repo.db.flush()

        return {
            "quiz_id": quiz.id,
            "title": quiz.title,
            "difficulty": payload.difficulty,
            "question_count": len(questions),
            "questions": questions,
            **metadata,
        }

    async def _save(self, repo: QuizRepository, payload: QuizGeneratorInput, user_id: int) -> dict:
        if not payload.questions:
            raise AgentValidationError("'questions' must contain at least one question.")
        normalised = []
        for item in payload.questions:
            question = self._normalise_question(
                item, list(_VALID_TYPES), payload.topic or "general"
            )
            if question is not None:
                normalised.append(question)
        if not normalised:
            raise AgentValidationError("No valid questions were supplied.")

        title = (payload.title or "Practice quiz").strip()[:200]
        quiz = await repo.create_quiz(
            user_id=user_id,
            title=title or "Practice quiz",
            difficulty=payload.difficulty,
            question_count=len(normalised),
            source_document_ids=json.dumps([payload.document_id] if payload.document_id else []),
        )
        for index, item in enumerate(normalised):
            await repo.add_question(
                quiz.id,
                question_index=index,
                question_type=item["question_type"],
                prompt=item["prompt"],
                correct_answer=item["correct_answer"],
                explainer=item["explainer"],
                options=json.dumps(item["options"]) if item["options"] else None,
                topic_tag=item.get("topic_tag"),
            )
        await repo.db.flush()
        return {"quiz_id": quiz.id, "question_count": len(normalised), "questions": normalised}

    async def _get(self, repo: QuizRepository, payload: QuizGeneratorInput, user_id: int) -> dict:
        if payload.quiz_id is None:
            raise AgentValidationError("'quiz_id' is required.")
        quiz = await repo.get_quiz_with_questions(payload.quiz_id, user_id)
        if quiz is None:
            raise AgentValidationError(
                "That quiz does not exist for the authenticated student."
            )
        return {
            "quiz_id": quiz.id,
            "title": quiz.title,
            "difficulty": quiz.difficulty,
            "questions": [
                {
                    "question_index": question.question_index,
                    "question_type": question.question_type,
                    "prompt": question.prompt,
                    "options": json.loads(question.options) if question.options else [],
                    "correct_answer": question.correct_answer,
                    "explainer": question.explainer,
                    "topic_tag": question.topic_tag,
                }
                for question in sorted(quiz.questions, key=lambda item: item.question_index)
            ],
        }

    async def _list(self, repo: QuizRepository, user_id: int) -> dict:
        quizzes, total = await repo.list_for_user(user_id, page=1, page_size=50)
        return {
            "total": total,
            "quizzes": [
                {
                    "quiz_id": quiz.id,
                    "title": quiz.title,
                    "difficulty": quiz.difficulty,
                    "question_count": quiz.question_count,
                }
                for quiz in quizzes
            ],
        }

    # ------------------------------------------------------------------
    # Content helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _normalise_types(values: list[str] | None) -> list[str]:
        if not values:
            return list(_VALID_TYPES)
        normalised = []
        for value in values:
            key = str(value).strip().lower().replace(" ", "_")
            key = _TYPE_ALIASES.get(key, key)
            if key in _VALID_TYPES and key not in normalised:
                normalised.append(key)
        return normalised or list(_VALID_TYPES)

    def _parse_questions(self, payload, requested_types: list[str], topic: str) -> list[dict]:
        if not isinstance(payload, list):
            return []
        questions: list[dict] = []
        for item in payload:
            question = self._normalise_question(item, requested_types, topic, strict_type=True)
            if question is not None:
                questions.append(question)
        return questions

    def _normalise_question(
        self,
        item,
        requested_types: list[str],
        topic: str,
        *,
        strict_type: bool = False,
    ) -> dict | None:
        if not isinstance(item, dict):
            return None
        question_type = self._normalise_type(item.get("type"))
        if question_type is None or (strict_type and question_type not in requested_types):
            return None
        prompt = str(item.get("prompt") or item.get("question") or "").strip()
        if not prompt:
            return None
        explanation = str(item.get("explanation") or item.get("explainer") or "").strip() \
            or "No explanation was provided by the model."
        question_topic = str(item.get("topic") or topic or "general").strip()[:100]

        if question_type == "multiple_choice":
            options = item.get("options")
            if not isinstance(options, list) or len(options) < 2:
                return None
            options = [str(option).strip() for option in options if str(option).strip()]
            correct = self._normalise_mcq_answer(item.get("correct_answer"), options)
            if correct is None:
                return None
            return {
                "question_type": "multiple_choice",
                "prompt": prompt,
                "options": options,
                "correct_answer": correct,
                "explainer": explanation,
                "topic_tag": question_topic,
            }
        if question_type == "true_false":
            correct = self._normalise_bool(item.get("correct_answer"))
            if correct is None:
                return None
            return {
                "question_type": "true_false",
                "prompt": prompt,
                "options": [],
                "correct_answer": correct,
                "explainer": explanation,
                "topic_tag": question_topic,
            }
        reference = str(item.get("correct_answer") or "").strip()
        if not reference:
            return None
        return {
            "question_type": "short_answer",
            "prompt": prompt,
            "options": [],
            "correct_answer": reference,
            "explainer": explanation,
            "topic_tag": question_topic,
        }

    def _deterministic_questions(
        self, material: str, topic: str, count: int, requested_types: list[str]
    ) -> list[dict]:
        fragments = sentences(material, min_length=40) or sentences(material, min_length=25)
        if not fragments:
            return []
        terms = keywords(material, 12)
        questions: list[dict] = []

        for index in range(count):
            fragment = fragments[index % len(fragments)]
            question_type = requested_types[index % len(requested_types)]
            topic_tag = (keywords(fragment, 1) or [topic or "general"])[0][:100]

            if question_type == "multiple_choice":
                item = self._build_mcq(fragment, terms, topic_tag, index)
                if item is not None:
                    questions.append(item)
                    continue
                replacement = next(
                    (alt for alt in ("true_false", "short_answer") if alt in requested_types),
                    None,
                )
                if replacement is None:
                    continue
                question_type = replacement

            if question_type == "true_false":
                questions.append(
                    {
                        "question_type": "true_false",
                        "prompt": f"True or False: {fragment}",
                        "options": [],
                        "correct_answer": "true",
                        "explainer": "This statement is quoted directly from the supplied material.",
                        "topic_tag": topic_tag,
                    }
                )
            else:
                questions.append(
                    {
                        "question_type": "short_answer",
                        "prompt": f"In your own words, explain: {one_line(fragment, 160)}",
                        "options": [],
                        "correct_answer": fragment,
                        "explainer": "Compare your answer with this sentence from the source.",
                        "topic_tag": topic_tag,
                    }
                )
        return questions

    @staticmethod
    def _build_mcq(fragment: str, terms: list[str], topic_tag: str, index: int) -> dict | None:
        candidate = next((term for term in keywords(fragment, 5) if term in terms), None)
        if candidate is None:
            return None
        distractors = [term for term in terms if term != candidate][:3]
        if len(distractors) < 3:
            return None
        prompt = re.sub(
            rf"\b{re.escape(candidate)}\b", "_____", fragment, count=1, flags=re.IGNORECASE
        )
        options = [candidate] + distractors
        shift = index % len(options)
        options = options[shift:] + options[:shift]
        correct_index = options.index(candidate)
        return {
            "question_type": "multiple_choice",
            "prompt": f"Fill in the blank: {prompt}",
            "options": options,
            "correct_answer": str(correct_index),
            "explainer": f"The source sentence names '{candidate}' at this position.",
            "topic_tag": topic_tag,
        }

    @staticmethod
    def _normalise_type(value) -> str | None:
        if value is None:
            return None
        key = str(value).strip().lower().replace(" ", "_")
        key = _TYPE_ALIASES.get(key, key)
        return key if key in _VALID_TYPES else None

    @staticmethod
    def _normalise_bool(value) -> str | None:
        if isinstance(value, bool):
            return "true" if value else "false"
        key = str(value or "").strip().lower()
        if key in ("true", "t", "yes"):
            return "true"
        if key in ("false", "f", "no"):
            return "false"
        return None

    @staticmethod
    def _normalise_mcq_answer(value, options: list[str]) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if text.isdigit() and int(text) < len(options):
            return str(int(text))
        if len(text) == 1 and text.upper() in "ABCDEFGH" and "ABCDEFGH".index(text.upper()) < len(options):
            return str("ABCDEFGH".index(text.upper()))
        for index, option in enumerate(options):
            if text.lower() == option.lower():
                return str(index)
        return None
