"""DocumentSearchTool — keyword search over one student's study documents."""
from __future__ import annotations

import logging
from pathlib import Path

from pydantic import Field
from sqlalchemy import select

from app.agent.exceptions import AgentError
from app.agent.tool_registry import BaseTool
from app.agent.tools.common import (
    DbToolInput,
    require_db,
    require_user_id,
    resolve_user_file,
)
from app.agent.tools.pdf_reader import extract_pdf_pages
from app.models import DocumentChunk, StudyDocument
from app.repositories.document_repository import DocumentRepository

logger = logging.getLogger("studyx.agent.tools.document_search")


def _snippet(text: str, query: str, radius: int = 140) -> str:
    lowered = text.lower()
    index = lowered.find(query.lower())
    if index < 0:
        return text[: radius * 2].strip()
    start = max(0, index - radius)
    end = min(len(text), index + len(query) + radius)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{' '.join(text[start:end].split())}{suffix}"


class DocumentSearchInput(DbToolInput):
    query: str = Field(min_length=1, max_length=200)
    limit: int = Field(default=5, ge=1, le=20)
    document_id: int | None = Field(default=None, ge=1)


class DocumentSearchTool(BaseTool):
    name = "document_search"
    description = (
        "Searches the authenticated student's uploaded documents for a keyword "
        "or phrase and returns snippets with file names and page numbers."
    )
    input_schema = DocumentSearchInput
    timeout_seconds = 20.0

    async def run(self, payload: DocumentSearchInput) -> dict:
        db = require_db(payload)
        user_id = require_user_id(payload)
        query = payload.query.strip()
        if not query:
            raise AgentError("Search query must not be empty.")

        repo = DocumentRepository(db)
        if payload.document_id is not None:
            document = await repo.get_by_id(payload.document_id, user_id=user_id)
            if document is None:
                return {
                    "query": query,
                    "results": [],
                    "count": 0,
                    "searched_documents": 0,
                    "message": "That document does not exist for this student.",
                }
            documents = [document]
        else:
            documents, _ = await repo.list_for_user(user_id, page=1, page_size=50)

        if not documents:
            return {
                "query": query,
                "results": [],
                "count": 0,
                "searched_documents": 0,
                "message": "No documents have been uploaded yet.",
            }

        document_ids = [document.id for document in documents]
        chunk_stmt = (
            select(DocumentChunk, StudyDocument)
            .join(StudyDocument, DocumentChunk.document_id == StudyDocument.id)
            .where(
                DocumentChunk.user_id == user_id,
                StudyDocument.user_id == user_id,
                DocumentChunk.document_id.in_(document_ids),
            )
            .order_by(DocumentChunk.document_id, DocumentChunk.chunk_index)
        )
        chunk_rows = (await db.execute(chunk_stmt)).all()

        units_by_document: dict[int, list[dict]] = {}
        names: dict[int, str] = {}
        for chunk, document in chunk_rows:
            names[document.id] = document.filename
            units_by_document.setdefault(document.id, []).append(
                {
                    "text": chunk.content,
                    "page": None,
                    "chunk_index": chunk.chunk_index + 1,
                }
            )

        for document in documents:
            names[document.id] = document.filename
            if units_by_document.get(document.id):
                continue
            units_by_document[document.id] = self._extract_units(document, user_id)

        results: list[dict] = []
        for document in documents:
            for unit in units_by_document.get(document.id, []):
                text = unit.get("text") or ""
                lowered = text.lower()
                count = lowered.count(query.lower())
                if count == 0:
                    continue
                results.append(
                    {
                        "document_id": document.id,
                        "document_name": names[document.id],
                        "page": unit.get("page"),
                        "chunk_index": unit.get("chunk_index"),
                        "score": count,
                        "snippet": _snippet(text, query),
                    }
                )

        results.sort(key=lambda item: (-item["score"], item["document_name"], item["page"] or 0))
        results = results[: payload.limit]

        return {
            "query": query,
            "results": results,
            "count": len(results),
            "searched_documents": len(documents),
            "semantic_search": False,
        }

    # ------------------------------------------------------------------
    # Fallback extraction for documents without stored chunks
    # ------------------------------------------------------------------
    def _extract_units(self, document: StudyDocument, user_id: int) -> list[dict]:
        try:
            path = resolve_user_file(document.stored_path, user_id)
        except Exception:  # noqa: BLE001 — never leak path checks to the caller
            logger.warning("Skipping document %s: unsafe stored path", document.id)
            return []
        if not path.exists() or not path.is_file():
            return []

        suffix = path.suffix.lower()
        units: list[dict] = []
        try:
            if suffix == ".pdf":
                extracted = extract_pdf_pages(path, max_pages=50)
                for page in extracted["pages"]:
                    if page["text"]:
                        units.append(
                            {"text": page["text"], "page": page["page"], "chunk_index": None}
                        )
            elif suffix in (".txt", ".md"):
                if path.stat().st_size > 2_000_000:
                    return []
                content = path.read_text(encoding="utf-8", errors="ignore")
                for index, paragraph in enumerate(content.split("\n\n"), start=1):
                    if paragraph.strip():
                        units.append(
                            {"text": paragraph.strip(), "page": None, "chunk_index": index}
                        )
        except AgentError:
            return []
        except OSError:
            return []
        return units
