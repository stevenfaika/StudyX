"""Skill 4 — exam preparation with generated and graded practice quizzes.

Supports multiple-choice, true/false, and short-answer questions, persists
quizzes and attempts for the authenticated student, computes scores, and
identifies weak topics from real submitted answers.
"""
from __future__ import annotations

import json
import re

from app.agent.context import SkillContext
from app.agent.exceptions import AgentError, AgentValidationError
from app.agent.intent_classifier import Intents
from app.agent.skill_registry import BaseSkill
from app.agent.skills.common import (
    MOCK_BANNER,
    call_tool,
    detect_count,
    detect_difficulty,
    fallback_warnings,
    memory_source_refs,
    require_db,
    used_tools,
)
from app.agent.state import SkillResult
from app.agent.tools.pdf_reader import PDFReaderTool
from app.agent.tools.quiz_generator import QuizGeneratorTool
from app.repositories.document_repository import DocumentRepository
from app.repositories.resource_repositories import (
    NotesRepository,
    ProgressRepository,
    QuizRepository,
)

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]{2,}")


class TestPrepSkill(BaseSkill):
    name = "test_prep"
    description = (
        "Generates practice quizzes (MCQ, true/false, short answer), grades "
        "submitted answers, records attempts, and reports weak topics."
    )
    supported_intents = (Intents.TEST_PREPARATION,)

    def validate_input(self, message: str) -> None:
        super().validate_input(message)

    async def execute(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        action = options.get("action")
        if not action:
            looks_like_submission = "answers" in options or bool(
                re.match(r"^\s*(submit|grade|check)\b", context.message, re.IGNORECASE)
            )
            action = "submit" if looks_like_submission else "generate"

        action = str(action).lower()
        if action == "submit":
            return await self._submit(context)
        if action != "generate":
            raise AgentValidationError(
                f"Unknown test-prep action '{action}'. Use generate or submit."
            )
        return await self._generate(context)

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    async def _generate(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        material, topic, document_id, notes_id, source_kind = await self._resolve_material(context)
        count = max(1, min(20, int(options.get("count") or detect_count(context.message, default=5))))
        difficulty = str(options.get("difficulty") or detect_difficulty(context.message))
        if difficulty not in ("easy", "medium", "hard"):
            difficulty = "medium"

        requested_types = options.get("question_types")
        if isinstance(requested_types, str):
            requested_types = [part.strip() for part in requested_types.split(",") if part.strip()]

        title = str(options.get("title") or (topic or "Practice quiz")).strip()[:200]

        data = await call_tool(
            context,
            "quiz_generator",
            {
                "user_id": context.user_id,
                "db": context.db,
                "action": "generate",
                "source_text": material or None,
                "topic": topic or None,
                "count": count,
                "difficulty": difficulty,
                "question_types": requested_types,
                "title": title,
                "document_id": document_id,
            },
            fallback_tool=QuizGeneratorTool(
                provider=context.llm, prompt_manager=context.prompts
            ),
        )

        questions = data["questions"]
        quiz_id = data["quiz_id"]
        title = data["title"]
        warnings = fallback_warnings(context)
        metadata: dict = {
            "provider": context.llm.name,
            "difficulty": difficulty,
            "source_kind": source_kind,
            "fallback": data.get("fallback", False),
            "quiz_id": quiz_id,
            "question_count": len(questions),
            "correct_answers": [item["correct_answer"] for item in questions],
        }
        for key in ("prompt_sent", "prompt_version", "raw_llm_output", "llm_model", "llm_latency_ms"):
            if key in data:
                metadata[key] = data[key]

        lines = [f"## Practice quiz #{quiz_id}" + (f" — {title}" if title.lower() != "practice quiz" else "")]
        lines += [
            f"Difficulty: {difficulty} · Questions: {len(questions)}",
        ]
        if context.llm.name == "mock":
            lines += ["", MOCK_BANNER]
        lines.append("")
        for index, item in enumerate(questions, start=1):
            type_label = {
                "multiple_choice": "MCQ",
                "true_false": "True/False",
                "short_answer": "Short answer",
            }[item["question_type"]]
            lines.append(f"**{index}. [{type_label}]** {item['prompt']}")
            if item["question_type"] == "multiple_choice":
                for letter, option in zip("ABCDEFGH", item["options"]):
                    lines.append(f"   {letter}. {option}")
                correct_index = int(item["correct_answer"])
                correct_text = item["options"][correct_index]
                lines.append(f"   - Correct answer: {chr(ord('A') + correct_index)}. {correct_text}")
            elif item["question_type"] == "true_false":
                lines.append(f"   - Correct answer: {item['correct_answer'].capitalize()}")
            else:
                lines.append(f"   - Reference answer: {item['correct_answer']}")
            lines.append(f"   - Why: {item['explainer']}")
            lines.append("")

        lines += [
            "Submit your answers as `options.answers` (question index -> answer), "
            "for example `{\"0\": \"B\", \"1\": \"true\"}`, and I will grade them.",
            "",
            f"_Quiz saved as #{quiz_id}; source: {source_kind}._",
        ]

        return SkillResult(
            text="\n".join(lines),
            source_refs=memory_source_refs(context),
            warnings=warnings,
            metadata=metadata,
            tools_used=used_tools(context, "quiz_generator"),
        )

    # ------------------------------------------------------------------
    # Submission + grading
    # ------------------------------------------------------------------
    async def _submit(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        raw_answers = options.get("answers")
        if not isinstance(raw_answers, dict) or not raw_answers:
            raise AgentValidationError(
                "Submitting a quiz requires 'answers' as an object mapping "
                "question index to the student's answer."
            )

        db = require_db(context)
        repo = QuizRepository(db)

        quiz_id = options.get("quiz_id")
        if quiz_id is None:
            match = re.search(r"quiz\s*#?\s*(\d+)", context.message, re.IGNORECASE)
            quiz_id = int(match.group(1)) if match else None
        if quiz_id is None:
            recent, _ = await repo.list_for_user(context.user_id, page=1, page_size=1)
            if not recent:
                raise AgentValidationError(
                    "You have no saved quizzes yet. Generate a quiz first."
                )
            quiz_id = recent[0].id

        quiz = await repo.get_quiz_with_questions(int(quiz_id), context.user_id)
        if quiz is None:
            raise AgentValidationError(
                "That quiz does not exist for the authenticated student."
            )
        if not quiz.questions:
            raise AgentError("That quiz has no questions to grade.")

        answers = {int(key): value for key, value in raw_answers.items()}
        results: list[dict] = []
        correct_count = 0
        topic_stats: dict[str, list[int]] = {}

        for question in sorted(quiz.questions, key=lambda item: item.question_index):
            student_answer = answers.get(question.question_index, "")
            is_correct = self._grade(question, student_answer)
            correct_count += int(is_correct)
            topic = question.topic_tag or f"quiz_{quiz.id}"
            bucket = topic_stats.setdefault(topic, [0, 0])
            bucket[0] += int(is_correct)
            bucket[1] += 1
            results.append(
                {
                    "question_index": question.question_index,
                    "question_type": question.question_type,
                    "correct": is_correct,
                    "student_answer": student_answer,
                    "correct_answer": question.correct_answer,
                    "explainer": question.explainer,
                    "topic": topic,
                }
            )

        total = len(quiz.questions)
        score = round((correct_count / total) * 100.0, 1)

        attempt = await repo.record_attempt(
            user_id=context.user_id,
            quiz_id=quiz.id,
            score_percentage=score,
            answers_json=json.dumps({str(key): value for key, value in answers.items()}, default=str),
            duration_seconds=options.get("duration_seconds"),
        )

        progress_repo = ProgressRepository(db)
        for result in results:
            record = await progress_repo.get_or_create(
                user_id=context.user_id, topic=result["topic"]
            )
            await progress_repo.update_mastery(
                record, 10.0 if result["correct"] else -5.0, quiz_signal=True
            )

        weak_topics = [
            topic
            for topic, (correct, attempted) in topic_stats.items()
            if attempted and (correct / attempted) < 0.5
        ]

        lines = [
            f"## Quiz #{quiz.id} results",
            f"**Score: {score}%** ({correct_count}/{total} correct)",
            f"Attempt saved as #{attempt.id}.",
            "",
        ]
        for result in results:
            status = "correct" if result["correct"] else "incorrect"
            lines.append(
                f"- Q{result['question_index'] + 1} ({result['question_type']}): {status}"
            )
            lines.append(f"  - Your answer: {result['student_answer'] or '(blank)'}")
            lines.append(f"  - Correct answer: {result['correct_answer']}")
            lines.append(f"  - Why: {result['explainer']}")
        if weak_topics:
            lines += ["", f"**Weak topics:** {', '.join(weak_topics)}"]
        elif correct_count == total:
            lines += ["", "**No weak topics detected in this attempt.**"]
        lines += [
            "",
            "_Short answers are graded by keyword overlap; review them manually if needed._",
        ]

        return SkillResult(
            text="\n".join(lines),
            source_refs=memory_source_refs(context),
            metadata={
                "quiz_id": quiz.id,
                "attempt_id": attempt.id,
                "score_percentage": score,
                "correct_count": correct_count,
                "question_count": total,
                "weak_topics": weak_topics,
                "provider": context.llm.name,
                "per_question": results,
            },
        )

    # ------------------------------------------------------------------
    # Grading helpers
    # ------------------------------------------------------------------
    def _grade(self, question, student_answer) -> bool:
        answer = "" if student_answer is None else str(student_answer).strip()
        if not answer:
            return False
        if question.question_type == "multiple_choice":
            return self._grade_multiple_choice(question, answer)
        if question.question_type == "true_false":
            return self._grade_true_false(question, answer)
        return self._grade_short_answer(question, answer)

    @staticmethod
    def _grade_multiple_choice(question, answer: str) -> bool:
        try:
            options = json.loads(question.options or "[]")
        except (ValueError, TypeError):
            options = []
        correct = str(question.correct_answer).strip()

        if answer.isdigit():
            return str(int(answer)) == correct
        if len(answer) == 1 and answer.upper() in "ABCDEFGH":
            return str("ABCDEFGH".index(answer.upper())) == correct
        if correct.isdigit() and int(correct) < len(options):
            expected = str(options[int(correct)]).strip().lower()
            if answer.lower() == expected:
                return True
        return answer.lower() == correct.lower()

    @staticmethod
    def _grade_true_false(question, answer: str) -> bool:
        normalised = answer.strip().lower()
        if normalised in ("t", "yes"):
            normalised = "true"
        elif normalised in ("f", "no"):
            normalised = "false"
        return normalised == str(question.correct_answer).strip().lower()

    @staticmethod
    def _grade_short_answer(question, answer: str) -> bool:
        reference = {word.lower() for word in _WORD_RE.findall(str(question.correct_answer))}
        if not reference:
            return False
        given = {word.lower() for word in _WORD_RE.findall(answer)}
        overlap = len(reference & given)
        return (overlap / len(reference)) >= 0.4

    # ------------------------------------------------------------------
    # Question builders
    # ------------------------------------------------------------------
    def _parse_questions(self, payload, requested_types: list[str], topic: str) -> list[dict]:
        if not isinstance(payload, list):
            return []
        questions: list[dict] = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            question_type = self._normalise_type(item.get("type"))
            if question_type is None or question_type not in requested_types:
                continue
            prompt = str(item.get("prompt") or item.get("question") or "").strip()
            if not prompt:
                continue
            explanation = str(item.get("explanation") or item.get("explainer") or "").strip() \
                or "No explanation was provided by the model."
            question_topic = str(item.get("topic") or topic or "general").strip()[:100]

            if question_type == "multiple_choice":
                options = item.get("options")
                if not isinstance(options, list) or len(options) < 2:
                    continue
                options = [str(option).strip() for option in options if str(option).strip()]
                correct = self._normalise_mcq_answer(item.get("correct_answer"), options)
                if correct is None:
                    continue
                questions.append(
                    {
                        "question_type": "multiple_choice",
                        "prompt": prompt,
                        "options": options,
                        "correct_answer": correct,
                        "explainer": explanation,
                        "topic_tag": question_topic,
                    }
                )
            elif question_type == "true_false":
                correct = self._normalise_bool(item.get("correct_answer"))
                if correct is None:
                    continue
                questions.append(
                    {
                        "question_type": "true_false",
                        "prompt": prompt,
                        "options": [],
                        "correct_answer": correct,
                        "explainer": explanation,
                        "topic_tag": question_topic,
                    }
                )
            else:
                reference = str(item.get("correct_answer") or "").strip()
                if not reference:
                    continue
                questions.append(
                    {
                        "question_type": "short_answer",
                        "prompt": prompt,
                        "options": [],
                        "correct_answer": reference,
                        "explainer": explanation,
                        "topic_tag": question_topic,
                    }
                )
        return questions

    def _deterministic_questions(
        self, material: str, topic: str, count: int, requested_types: list[str]
    ) -> list[dict]:
        fragments = sentences(material, min_length=40)
        if not fragments:
            fragments = sentences(material, min_length=25)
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

    def _build_mcq(
        self, fragment: str, terms: list[str], topic_tag: str, index: int
    ) -> dict | None:
        candidate = next(
            (term for term in keywords(fragment, 5) if term in terms), None
        )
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

    # ------------------------------------------------------------------
    # Source handling and persistence
    # ------------------------------------------------------------------
    async def _resolve_material(
        self, context: SkillContext
    ) -> tuple[str, str, int | None, int | None, str]:
        options = context.options or {}

        if options.get("source_text"):
            return (
                str(options["source_text"]).strip(),
                str(options.get("topic") or ""),
                None,
                None,
                "options.source_text",
            )

        notes_id = options.get("notes_id")
        if notes_id is not None:
            note = await NotesRepository(require_db(context)).get_by_id(
                int(notes_id), user_id=context.user_id
            )
            if note is None:
                raise AgentValidationError(
                    "That note does not exist for the authenticated student."
                )
            return note.content, note.title, None, note.id, "note"

        document_id = options.get("document_id")
        if document_id is not None:
            doc = await DocumentRepository(require_db(context)).get_by_id(
                int(document_id), user_id=context.user_id
            )
            if doc is None:
                raise AgentValidationError(
                    "That document does not exist for the authenticated student."
                )
            chunks = sorted(doc.chunks, key=lambda chunk: chunk.chunk_index)
            text = "\n".join(chunk.content for chunk in chunks).strip()
            if not text:
                try:
                    extracted = await call_tool(
                        context,
                        "pdf_reader",
                        {
                            "user_id": context.user_id,
                            "db": context.db,
                            "document_id": doc.id,
                        },
                        fallback_tool=PDFReaderTool(),
                    )
                    text = (extracted.get("text") or "").strip()
                except Exception:  # noqa: BLE001 — fall through to the clear error
                    text = ""
                if text:
                    return text, doc.course_tag or doc.filename, doc.id, None, "document_pdf"
                raise AgentValidationError(
                    "That document has no extractable text. Paste the text instead."
                )
            return text, doc.course_tag or doc.filename, doc.id, None, "document"

        topic = str(options.get("topic") or "").strip()
        if topic:
            return "", topic, None, None, "options.topic"

        cleaned = re.sub(
            r"^\s*(?:please\s+)?(?:quiz me on|test me on|make|create|generate)\s+",
            "",
            context.message,
            flags=re.IGNORECASE,
        ).strip(" :\n")
        if ":" in context.message:
            head, tail = context.message.split(":", 1)
            if len(tail.strip()) >= 80:
                return tail.strip(), head.strip(), None, None, "message"
        return "", cleaned, None, None, "message"

    async def _persist_quiz(
        self,
        context: SkillContext,
        *,
        title: str,
        difficulty: str,
        questions: list[dict],
        document_id: int | None,
    ):
        repo = QuizRepository(require_db(context))
        try:
            quiz = await repo.create_quiz(
                user_id=context.user_id,
                title=title or "Practice quiz",
                difficulty=difficulty,
                question_count=len(questions),
                source_document_ids=json.dumps([document_id] if document_id else []),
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
            return quiz
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to save quiz for user %s", context.user_id)
            try:
                await context.db.rollback()  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001
                pass
            raise AgentError("The practice quiz could not be saved. Please try again.") from exc

    # ------------------------------------------------------------------
    # Small normalisers
    # ------------------------------------------------------------------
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
