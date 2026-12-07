"""FileManagerTool — safe document management for the authenticated student."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.agent.exceptions import AgentError, AgentValidationError
from app.agent.tool_registry import BaseTool
from app.agent.tools.common import (
    DbToolInput,
    require_db,
    require_user_id,
    resolve_user_file,
    upload_base_dir,
)
from app.repositories.document_repository import DocumentRepository


class FileManagerInput(DbToolInput):
    action: Literal["list", "get", "delete", "exists", "validate_path"] = "list"
    document_id: int | None = Field(default=None, ge=1)
    file_path: str | None = None


class FileManagerTool(BaseTool):
    name = "file_manager"
    description = (
        "Lists, inspects, and deletes the authenticated student's uploaded "
        "documents with path-traversal and ownership protection."
    )
    input_schema = FileManagerInput
    timeout_seconds = 10.0

    async def run(self, payload: FileManagerInput) -> dict:
        db = require_db(payload)
        user_id = require_user_id(payload)

        if payload.action == "validate_path":
            if not payload.file_path:
                raise AgentValidationError("'file_path' is required.")
            path = resolve_user_file(payload.file_path, user_id)
            return {
                "valid": True,
                "relative_path": path.relative_to(upload_base_dir()).as_posix(),
                "exists": path.exists(),
            }

        if payload.action == "exists":
            if payload.document_id is not None:
                document = await self._require_document(db, payload.document_id, user_id)
                path = resolve_user_file(document.stored_path, user_id)
                return {
                    "document_id": document.id,
                    "exists_in_database": True,
                    "file_exists": path.exists(),
                }
            if payload.file_path:
                path = resolve_user_file(payload.file_path, user_id)
                return {
                    "document_id": None,
                    "exists_in_database": False,
                    "file_exists": path.exists(),
                }
            raise AgentValidationError("Provide 'document_id' or 'file_path'.")

        repo = DocumentRepository(db)
        if payload.action == "list":
            documents, total = await repo.list_for_user(user_id, page=1, page_size=100)
            items = []
            for document in documents:
                try:
                    path = resolve_user_file(document.stored_path, user_id)
                    exists = path.exists()
                except AgentValidationError:
                    exists = False
                items.append(self._metadata(document, exists))
            return {"total": total, "documents": items}

        document = await self._require_document(db, payload.document_id, user_id)
        path = resolve_user_file(document.stored_path, user_id)

        if payload.action == "get":
            metadata = self._metadata(document, path.exists())
            metadata["relative_path"] = path.relative_to(upload_base_dir()).as_posix()
            return metadata

        # delete
        try:
            if path.exists() and path.is_file():
                path.unlink()
        except OSError as exc:
            raise AgentError("The document file could not be removed from storage.") from exc
        document_id = document.id
        await repo.delete(document)
        await db.flush()
        return {"deleted": True, "document_id": document_id}

    @staticmethod
    async def _require_document(db, document_id: int | None, user_id: int):
        if document_id is None:
            raise AgentValidationError("'document_id' is required for this action.")
        document = await DocumentRepository(db).get_by_id(document_id, user_id=user_id)
        if document is None:
            raise AgentValidationError(
                "That document does not exist for the authenticated student."
            )
        return document

    @staticmethod
    def _metadata(document, file_exists: bool) -> dict:
        return {
            "document_id": document.id,
            "filename": document.filename,
            "file_size_bytes": document.file_size_bytes,
            "mime_type": document.mime_type,
            "course_tag": document.course_tag,
            "topic_tags": document.topic_tags,
            "file_exists": file_exists,
        }
