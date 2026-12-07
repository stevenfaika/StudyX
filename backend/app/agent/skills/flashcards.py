"""Skill 3 — flashcard generation, retrieval, and review.

Flashcards are persisted under the authenticated student's id. Generation uses
the LLM when a real provider is configured; with MockProvider the skill builds
deterministic cards by extracting questions from the supplied material and
labels the result as fallback output.
"""
from __future__ import annotations

import re

from app.agent.context import SkillContext
from app.agent.exceptions import AgentError, AgentValidationError, SkillUnavailableError
from app.agent.intent_classifier import Intents
from app.agent.skill_registry import BaseSkill
from app.agent.skills.common import (
    MOCK_BANNER,
    call_llm,
    call_tool,
    detect_count,
    detect_difficulty,
    fallback_warnings,
    keywords,
    memory_source_refs,
    parse_json_payload,
    require_db,
    sentences,
    strip_command_prefix,
    used_tools,
)
from app.agent.state import SkillResult
from app.agent.tools.flashcard_tool import FlashcardTool
from app.agent.tools.pdf_reader import PDFReaderTool
from app.repositories.document_repository import DocumentRepository
from app.repositories.resource_repositories import NotesRepository

_TOPIC_PREFIX_RE = (
    r"^\s*(?:please\s+)?(?:make|create|generate|build)\s+(?:me\s+)?(?:some\s+)?"
    r"flashcards?\s*(?:for|on|about|from)?\s*"
)

_CARD_INSTRUCTIONS = (
    "Create active-recall flashcards. Return ONLY a JSON array of objects with "
    'exactly the keys "front" and "back". Each front must be a single clear '
    "question or cloze prompt; each back must be a concise answer. "
    "Do not wrap the array in prose."
)


class FlashcardSkill(BaseSkill):
    name = "flashcards"
    description = (
        "Creates, saves, lists, and reviews active-recall flashcards for the "
        "authenticated student."
    )
    supported_intents = (Intents.GENERATE_FLASHCARDS,)

    def validate_input(self, message: str) -> None:
        super().validate_input(message)

    async def execute(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        action = str(options.get("action") or "generate").strip().lower()
        if action == "list":
            return await self._list(context)
        if action == "review":
            return await self._review(context)
        if action != "generate":
            raise AgentValidationError(
                f"Unknown flashcard action '{action}'. Use generate, list, or review."
            )
        return await self._generate(context)

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    async def _generate(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        material, topic, document_id, notes_id, source_kind = await self._resolve_material(context)
        count = int(options.get("count") or detect_count(context.message, default=5))
        count = max(1, min(20, count))
        difficulty = str(options.get("difficulty") or detect_difficulty(context.message))
        if difficulty not in ("easy", "medium", "hard"):
            difficulty = "medium"

        warnings = fallback_warnings(context)
        metadata: dict = {
            "provider": context.llm.name,
            "difficulty": difficulty,
            "source_kind": source_kind,
        }

        if context.llm.name == "mock":
            if len(material.strip()) < 60:
                raise SkillUnavailableError(
                    "Flashcard generation from a topic alone needs a real LLM provider. "
                    "With the deterministic MockProvider, paste the study material "
                    "(60+ characters) so cards can be extracted from it."
                )
            cards = self._deterministic_cards(material, count)
            metadata["fallback"] = True
        else:
            if not material.strip() and not topic:
                raise SkillUnavailableError(
                    "Please supply study material or a topic for the flashcards."
                )
            bundle, response = await call_llm(
                context, extra_instructions=_CARD_INSTRUCTIONS, temperature=0.3
            )
            cards = self._parse_cards(parse_json_payload(response.text))
            if not cards:
                raise AgentError(
                    "The AI response could not be parsed into flashcards. Please try again."
                )
            cards = cards[:count]
            metadata.update(
                {
                    "prompt_sent": bundle.user,
                    "prompt_version": bundle.version,
                    "raw_llm_output": response.text,
                    "llm_model": response.model,
                    "llm_latency_ms": response.latency_ms,
                    "fallback": False,
                }
            )

        if not cards:
            raise SkillUnavailableError(
                "Not enough distinct study material was found to build flashcards. "
                "Please provide a longer passage."
            )

        title = str(options.get("title") or topic or "Flashcard set").strip()[:200]
        created = await call_tool(
            context,
            "flashcard_tool",
            {
                "user_id": context.user_id,
                "db": context.db,
                "action": "create",
                "title": title,
                "cards": [{"front": front, "back": back} for front, back in cards],
                "source_document_id": document_id,
                "source_notes_id": notes_id,
            },
            fallback_tool=FlashcardTool(),
        )
        set_id = created["set_id"]
        metadata.update({"flashcard_set_id": set_id, "card_count": created["created"]})

        lines = [
            f"**Saved {created['created']} flashcards** in set #{set_id} "
            f"(difficulty: {difficulty}).",
        ]
        if context.llm.name == "mock":
            lines += ["", MOCK_BANNER]
        lines += [""]
        for index, (front, back) in enumerate(cards, start=1):
            lines.append(f"{index}. **{front}**")
            lines.append(f"   - Answer: {back}")
        lines += [
            "",
            "Review them with `GET /api/v1/flashcards/due` and record recall with "
            "`POST /api/v1/flashcards/{card_id}/review`.",
        ]

        return SkillResult(
            text="\n".join(lines),
            source_refs=memory_source_refs(context),
            warnings=warnings,
            metadata=metadata,
            tools_used=used_tools(context, "flashcard_tool"),
        )

    # ------------------------------------------------------------------
    # Retrieval / review actions
    # ------------------------------------------------------------------
    async def _list(self, context: SkillContext) -> SkillResult:
        data = await call_tool(
            context,
            "flashcard_tool",
            {"user_id": context.user_id, "db": context.db, "action": "list_sets"},
            fallback_tool=FlashcardTool(),
        )
        sets = data["sets"]
        due_count = data["due_count"]

        if not sets:
            return SkillResult(
                text="You have no flashcard sets yet. Ask me to create some from your study material.",
                metadata={"card_sets": 0, "due_cards": due_count},
                tools_used=used_tools(context, "flashcard_tool"),
            )

        lines = [
            f"You have {data['total']} flashcard set(s); {due_count} card(s) due for review.",
            "",
        ]
        for flashcard_set in sets:
            lines.append(f"- Set #{flashcard_set['set_id']}: {flashcard_set['title']}")
        return SkillResult(
            text="\n".join(lines),
            metadata={"card_sets": data["total"], "due_cards": due_count},
            tools_used=used_tools(context, "flashcard_tool"),
        )

    async def _review(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        card_id = options.get("card_id")
        if card_id is None:
            raise AgentValidationError("Reviewing a flashcard requires 'card_id'.")
        remembered = bool(options.get("remembered", True))

        data = await call_tool(
            context,
            "flashcard_tool",
            {
                "user_id": context.user_id,
                "db": context.db,
                "action": "review",
                "card_id": int(card_id),
                "remembered": remembered,
            },
            fallback_tool=FlashcardTool(),
        )

        verb = "remembered" if remembered else "did not remember"
        return SkillResult(
            text=(
                f"Card #{data['card_id']} updated: you {verb} it. "
                f"Next review in {data['interval_days']} day(s) (box {data['box']})."
            ),
            metadata={
                "card_id": data["card_id"],
                "box": data["box"],
                "next_review_date": data["next_review_date"],
            },
            tools_used=used_tools(context, "flashcard_tool"),
        )

    # ------------------------------------------------------------------
    # Source handling
    # ------------------------------------------------------------------
    async def _resolve_material(
        self, context: SkillContext
    ) -> tuple[str, str, int | None, int | None, str]:
        options = context.options or {}

        if options.get("source_text"):
            text = str(options["source_text"]).strip()
            return text, str(options.get("topic") or ""), None, None, "options.source_text"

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

        if options.get("topic"):
            topic = str(options["topic"]).strip()
            return "", topic, None, None, "options.topic"

        message = context.message
        if ":" in message:
            head, tail = message.split(":", 1)
            if len(tail.strip()) >= 60:
                return tail.strip(), head.strip(), None, None, "message"

        topic = strip_command_prefix(message, _TOPIC_PREFIX_RE)
        return "", topic, None, None, "message"

    # ------------------------------------------------------------------
    # Deterministic + LLM card builders
    # ------------------------------------------------------------------
    def _deterministic_cards(self, material: str, count: int) -> list[tuple[str, str]]:
        fragments = sentences(material, min_length=35)
        if len(fragments) < count:
            fragments += [
                fragment
                for fragment in sentences(material, min_length=20)
                if fragment not in fragments
            ]

        cards: list[tuple[str, str]] = []
        used_terms: set[str] = set()
        for fragment in fragments:
            if len(cards) >= count:
                break
            term = self._pick_term(fragment, used_terms)
            if not term:
                continue
            used_terms.add(term)
            cards.append(
                (f"What does the source say about \"{term}\"?", fragment)
            )
        return cards

    @staticmethod
    def _pick_term(fragment: str, used: set[str]) -> str | None:
        for term in keywords(fragment, 6):
            if term not in used and len(term) >= 4:
                return term
        words = re.findall(r"[A-Za-z][A-Za-z'-]{4,}", fragment)
        for word in words:
            lowered = word.lower()
            if lowered not in used:
                return lowered
        return None

    @staticmethod
    def _parse_cards(payload) -> list[tuple[str, str]]:
        if not isinstance(payload, list):
            return []
        cards: list[tuple[str, str]] = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            front = str(item.get("front") or item.get("question") or "").strip()
            back = str(item.get("back") or item.get("answer") or "").strip()
            if front and back:
                cards.append((front[:2000], back[:4000]))
        return cards

