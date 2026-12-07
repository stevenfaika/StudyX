"""FlashcardTool — validated flashcard CRUD for the authenticated student."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import Field

from app.agent.exceptions import AgentValidationError
from app.agent.tool_registry import BaseTool
from app.agent.tools.common import DbToolInput, require_db, require_user_id
from app.models import Flashcard
from app.repositories.resource_repositories import FlashcardRepository

_INTERVALS = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}


class FlashcardInput(DbToolInput):
    action: Literal[
        "create", "list_sets", "list_cards", "get", "update", "delete", "review"
    ] = "create"
    set_id: int | None = Field(default=None, ge=1)
    card_id: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, max_length=200)
    front: str | None = Field(default=None, max_length=2000)
    back: str | None = Field(default=None, max_length=5000)
    card_type: str = Field(default="QA", max_length=30)
    cards: list[dict] | None = None
    source_document_id: int | None = Field(default=None, ge=1)
    source_notes_id: int | None = Field(default=None, ge=1)
    remembered: bool = True


class FlashcardTool(BaseTool):
    name = "flashcard_tool"
    description = (
        "Creates, lists, updates, reviews, and deletes flashcards and flashcard "
        "sets owned by the authenticated student."
    )
    input_schema = FlashcardInput
    timeout_seconds = 10.0

    async def run(self, payload: FlashcardInput) -> dict:
        db = require_db(payload)
        user_id = require_user_id(payload)
        repo = FlashcardRepository(db)

        if payload.action == "create":
            return await self._create(repo, payload, user_id)
        if payload.action == "list_sets":
            sets, total = await repo.list_sets(user_id, page=1, page_size=50)
            due = await repo.list_due_today(user_id)
            return {
                "total": total,
                "due_count": len(due),
                "sets": [{"set_id": item.id, "title": item.title} for item in sets],
            }
        if payload.action == "list_cards":
            if payload.set_id is None:
                raise AgentValidationError("'set_id' is required to list cards.")
            card_set = await repo.get_set_with_cards(payload.set_id, user_id)
            if card_set is None:
                raise AgentValidationError(
                    "That flashcard set does not exist for the authenticated student."
                )
            return {
                "set_id": card_set.id,
                "title": card_set.title,
                "cards": [self._card_dict(card) for card in card_set.flashcards],
            }
        if payload.action == "get":
            card = await self._require_card(repo, payload.card_id, user_id)
            return self._card_dict(card)
        if payload.action == "update":
            card = await self._require_card(repo, payload.card_id, user_id)
            changed = False
            if payload.front is not None:
                card.front_text = self._require_text(payload.front, "front")
                changed = True
            if payload.back is not None:
                card.back_text = self._require_text(payload.back, "back")
                changed = True
            if payload.card_type:
                card.card_type = payload.card_type
                changed = True
            if not changed:
                raise AgentValidationError("Provide at least one field to update.")
            await db.flush()
            return self._card_dict(card)
        if payload.action == "delete":
            return await self._delete(repo, db, payload, user_id)
        return await self._review(repo, db, payload, user_id)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    async def _create(self, repo: FlashcardRepository, payload: FlashcardInput, user_id: int) -> dict:
        cards: list[tuple[str, str]] = []
        if payload.cards:
            for item in payload.cards:
                if not isinstance(item, dict):
                    raise AgentValidationError("Each card must be an object with front/back.")
                front = self._require_text(item.get("front"), "front")
                back = self._require_text(item.get("back"), "back")
                cards.append((front, back))
        else:
            front = self._require_text(payload.front, "front")
            back = self._require_text(payload.back, "back")
            cards.append((front, back))

        if payload.set_id is not None:
            card_set = await repo.get_set_with_cards(payload.set_id, user_id)
            if card_set is None:
                raise AgentValidationError(
                    "That flashcard set does not exist for the authenticated student."
                )
        else:
            title = (payload.title or "Flashcard set").strip()[:200]
            card_set = await repo.create_set(
                user_id=user_id,
                title=title or "Flashcard set",
                source_document_id=payload.source_document_id,
                source_notes_id=payload.source_notes_id,
            )

        next_review = datetime.now(timezone.utc).date() + timedelta(days=1)
        created: list[Flashcard] = []
        for front, back in cards:
            created.append(
                await repo.add_card(
                    user_id=user_id,
                    flashcard_set_id=card_set.id,
                    card_type=payload.card_type or "QA",
                    front_text=front,
                    back_text=back,
                    next_review_date=next_review,
                )
            )
        return {
            "set_id": card_set.id,
            "created": len(created),
            "card_ids": [card.id for card in created],
            "cards": [self._card_dict(card) for card in created],
        }

    async def _delete(self, repo, db, payload: FlashcardInput, user_id: int) -> dict:
        if payload.card_id is not None:
            card = await self._require_card(repo, payload.card_id, user_id)
            card_id = card.id
            await db.delete(card)
            await db.flush()
            return {"deleted": True, "card_id": card_id}
        if payload.set_id is not None:
            card_set = await repo.get_set_with_cards(payload.set_id, user_id)
            if card_set is None:
                raise AgentValidationError(
                    "That flashcard set does not exist for the authenticated student."
                )
            set_id = card_set.id
            await repo.delete_set(card_set)
            await db.flush()
            return {"deleted": True, "set_id": set_id}
        raise AgentValidationError("Provide 'card_id' or 'set_id' to delete.")

    async def _review(self, repo, db, payload: FlashcardInput, user_id: int) -> dict:
        card = await self._require_card(repo, payload.card_id, user_id)
        card.box = min(card.box + 1, 5) if payload.remembered else max(1, card.box - 1)
        today = datetime.now(timezone.utc).date()
        card.next_review_date = today + timedelta(days=_INTERVALS.get(card.box, 1))
        card.last_reviewed = datetime.now(timezone.utc)
        await db.flush()
        return {
            "card_id": card.id,
            "remembered": payload.remembered,
            "box": card.box,
            "interval_days": _INTERVALS.get(card.box, 1),
            "next_review_date": card.next_review_date.isoformat(),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    async def _require_card(repo: FlashcardRepository, card_id: int | None, user_id: int) -> Flashcard:
        if card_id is None:
            raise AgentValidationError("'card_id' is required.")
        card = await repo.get_card(card_id, user_id)
        if card is None:
            raise AgentValidationError(
                "That flashcard does not exist for the authenticated student."
            )
        return card

    @staticmethod
    def _require_text(value, field: str) -> str:
        text = str(value or "").strip()
        if not text:
            raise AgentValidationError(f"'{field}' must not be empty.")
        return text

    @staticmethod
    def _card_dict(card: Flashcard) -> dict:
        return {
            "card_id": card.id,
            "set_id": card.flashcard_set_id,
            "card_type": card.card_type,
            "front": card.front_text,
            "back": card.back_text,
            "box": card.box,
            "next_review_date": card.next_review_date.isoformat()
            if hasattr(card.next_review_date, "isoformat")
            else str(card.next_review_date),
        }
