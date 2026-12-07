"""PDFReaderTool — extract page-by-page text from an owned PDF."""
from __future__ import annotations

import logging
from pathlib import Path

from pydantic import Field

from app.agent.exceptions import AgentError, AgentValidationError
from app.agent.tool_registry import BaseTool
from app.agent.tools.common import (
    DbToolInput,
    require_db,
    require_user_id,
    resolve_user_file,
)
from app.repositories.document_repository import DocumentRepository

logger = logging.getLogger("studyx.agent.tools.pdf_reader")

try:  # PyMuPDF is an optional runtime dependency for this tool.
    import pymupdf  # type: ignore
except ImportError:  # pragma: no cover - exercised only when the package is absent
    pymupdf = None


def extract_pdf_pages(path: Path, *, max_pages: int = 200) -> dict:
    """Extract text page by page. Shared with DocumentSearchTool."""
    if pymupdf is None:
        raise AgentError("PDF extraction is unavailable: PyMuPDF is not installed.")

    try:
        document = pymupdf.open(str(path))
    except Exception as exc:  # noqa: BLE001 — third-party error types vary
        logger.warning("Could not open PDF: %s", exc.__class__.__name__)
        raise AgentError("The PDF could not be opened or is corrupted.") from exc

    pages: list[dict] = []
    empty_pages = 0
    try:
        page_count = document.page_count
        limit = min(page_count, max(1, max_pages))
        for index in range(limit):
            page = document.load_page(index)
            try:
                text = page.get_text("text") or ""
            except Exception:  # noqa: BLE001
                text = ""
            text = text.strip()
            if not text:
                empty_pages += 1
            pages.append({"page": index + 1, "text": text, "char_count": len(text)})
    finally:
        document.close()

    full_text = "\n\n".join(page["text"] for page in pages if page["text"]).strip()
    return {
        "page_count": page_count,
        "pages_read": len(pages),
        "pages": pages,
        "text": full_text,
        "word_count": len(full_text.split()),
        "char_count": len(full_text),
        "empty_pages": empty_pages,
        "truncated": page_count > len(pages),
        "scanned_likely": len(pages) > 0 and not full_text,
    }


class PDFReaderInput(DbToolInput):
    document_id: int | None = Field(default=None, ge=1)
    file_path: str | None = None
    max_pages: int = Field(default=200, ge=1, le=1000)


class PDFReaderTool(BaseTool):
    name = "pdf_reader"
    description = (
        "Extracts readable text page by page from an uploaded PDF owned by the "
        "authenticated student."
    )
    input_schema = PDFReaderInput
    timeout_seconds = 30.0

    async def run(self, payload: PDFReaderInput) -> dict:
        db = require_db(payload)
        user_id = require_user_id(payload)

        source_name: str | None = None
        document_id = payload.document_id

        if document_id is not None:
            document = await DocumentRepository(db).get_by_id(document_id, user_id=user_id)
            if document is None:
                raise AgentValidationError(
                    "That document does not exist for the authenticated student."
                )
            suffix = Path(document.filename).suffix.lower()
            if suffix != ".pdf" and "pdf" not in (document.mime_type or "").lower():
                raise AgentValidationError("That document is not a PDF.")
            source_name = document.filename
            path = resolve_user_file(document.stored_path, user_id)
        elif payload.file_path:
            path = resolve_user_file(payload.file_path, user_id)
            if path.suffix.lower() != ".pdf":
                raise AgentValidationError("Only .pdf files can be read by this tool.")
            source_name = path.name
        else:
            raise AgentValidationError(
                "Provide either 'document_id' or a 'file_path' inside your upload folder."
            )

        if not path.exists() or not path.is_file():
            raise AgentValidationError("The PDF file does not exist on disk.")

        extracted = extract_pdf_pages(path, max_pages=payload.max_pages)
        result = {
            "document_id": document_id,
            "source_name": source_name,
            **extracted,
        }
        if extracted["scanned_likely"]:
            result["message"] = (
                "No extractable text was found. This looks like a scanned or "
                "image-only PDF; OCR is not available in this build."
            )
        return result
