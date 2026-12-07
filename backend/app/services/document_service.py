"""Document upload service — validation, file save, metadata persistence.

PDF text extraction is intentionally a stub — the architecture docs flag this
for a later step, and Step 3 is about building the durable upload surface.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import StudyDocument
from app.repositories.document_repository import DocumentRepository
from app.schemas.resource import DocumentResponse
from app.utils.errors import AppError, bad_request, not_found, forbidden
from app.utils.pagination import paginate

settings = get_settings()


class DocumentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = DocumentRepository(db)

    # ---------- Public API ----------
    async def upload(
        self,
        *,
        user_id: int,
        file: UploadFile,
        course_tag: str = "",
    ) -> DocumentResponse:
        await self._validate(file)

        ext = self._extension(file.filename or "")
        filename_on_disk = f"{uuid.uuid4().hex}{ext}"
        target_dir = settings.upload_dir / str(user_id)
        target_dir.mkdir(parents=True, exist_ok=True)
        stored_path = target_dir / filename_on_disk

        size = 0
        content_type = file.content_type or self._guess_mime(ext)
        try:
            with stored_path.open("wb") as f:
                while True:
                    chunk = await file.read(1024 * 1024)  # 1 MB at a time
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > settings.max_upload_bytes:
                        raise bad_request(
                            f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit",
                            error_code="DOC_TOO_LARGE",
                        )
                    f.write(chunk)
        except AppError:
            if stored_path.exists():
                stored_path.unlink(missing_ok=True)
            raise

        doc = await self.repo.create(
            user_id=user_id,
            filename=file.filename or filename_on_disk,
            stored_path=str(stored_path),
            file_size_bytes=size,
            mime_type=content_type,
            course_tag=course_tag.strip()[:100],
            topic_tags="",
        )
        return DocumentResponse.model_validate(doc)

    async def list(
        self,
        *,
        user_id: int,
        course_tag: str | None = None,
        q: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        items, total = await self.repo.list_for_user(
            user_id, course_tag=course_tag, q=q, page=page, page_size=page_size
        )
        return paginate([DocumentResponse.model_validate(d) for d in items], total, page, page_size)

    async def get(self, *, user_id: int, doc_id: int) -> DocumentResponse:
        doc = await self._get_owned(doc_id, user_id)
        return DocumentResponse.model_validate(doc)

    async def get_owned_model(self, *, user_id: int, doc_id: int) -> StudyDocument:
        """Return the ORM row (including stored_path) for authenticated downloads."""
        return await self._get_owned(doc_id, user_id)

    async def _get_owned(self, doc_id: int, user_id: int) -> StudyDocument:
        doc = await self.repo.get_by_id(doc_id)
        if not doc:
            raise not_found("Document", error_code="DOC_NOT_FOUND")
        if doc.user_id != user_id:
            raise forbidden("Access denied", error_code="DOC_FORBIDDEN")
        return doc

    async def delete(self, *, user_id: int, doc_id: int) -> None:
        doc = await self.repo.get_by_id(doc_id)
        if not doc:
            raise not_found("Document", error_code="DOC_NOT_FOUND")
        if doc.user_id != user_id:
            raise forbidden("Access denied", error_code="DOC_FORBIDDEN")
        # Remove file from disk before DB cascade (so DB state cannot be
        # orphaned — though cascade covers children automatically).
        path = Path(doc.stored_path)
        if path.exists():
            try:
                path.unlink()
            except OSError:
                # File may have been moved; don't block deletion.
                pass
        await self.repo.delete(doc)

    async def update_tags(
        self, *, user_id: int, doc_id: int, course_tag: str | None = None, topic_tags: str | None = None
    ) -> DocumentResponse:
        doc = await self.repo.get_by_id(doc_id)
        if not doc:
            raise not_found("Document", error_code="DOC_NOT_FOUND")
        if doc.user_id != user_id:
            raise forbidden("Access denied", error_code="DOC_FORBIDDEN")
        await self.repo.update(doc, course_tag=course_tag, topic_tags=topic_tags)
        return DocumentResponse.model_validate(doc)

    # ---------- Internals ----------
    async def _validate(self, file: UploadFile) -> None:
        if not file or not file.filename:
            raise bad_request("No file provided", error_code="DOC_NO_FILE")
        ext = self._extension(file.filename)
        if ext not in settings.allowed_extensions_list:
            raise bad_request(
                f"Unsupported file type '{ext}'. Allowed: {', '.join(settings.allowed_extensions_list)}",
                error_code="DOC_INVALID_TYPE",
            )

    @staticmethod
    def _extension(filename: str) -> str:
        ext = Path(filename).suffix.lower()
        return ext.lstrip(".")

    @staticmethod
    def _guess_mime(ext: str) -> str:
        # ext here is already without the leading dot (from _extension).
        return {
            "pdf": "application/pdf",
            "txt": "text/plain",
            "md": "text/markdown",
        }.get(ext, "application/octet-stream")
