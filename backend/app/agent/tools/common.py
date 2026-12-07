"""Shared helpers and schemas for Step 6 agent tools."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.agent.exceptions import AgentValidationError
from app.core.config import get_settings


class DbToolInput(BaseModel):
    """Common payload for tools that read or write the request-scoped database."""

    model_config = ConfigDict(arbitrary_types_allowed=True, extra="ignore")

    user_id: int = Field(gt=0, description="Authenticated student id")
    db: Any = Field(default=None, description="Request-scoped AsyncSession")


def as_dict(payload: Any) -> dict[str, Any]:
    if isinstance(payload, BaseModel):
        return payload.model_dump()
    if isinstance(payload, dict):
        return payload
    raise AgentValidationError("Tool payload must be a mapping.")


def require_db(payload: Any):
    data = as_dict(payload)
    db = data.get("db")
    if db is None:
        raise AgentValidationError("This tool requires a database session.")
    return db


def require_user_id(payload: Any) -> int:
    data = as_dict(payload)
    user_id = data.get("user_id")
    try:
        user_id = int(user_id)
    except (TypeError, ValueError) as exc:
        raise AgentValidationError("A valid authenticated user id is required.") from exc
    if user_id <= 0:
        raise AgentValidationError("A valid authenticated user id is required.")
    return user_id


def upload_base_dir() -> Path:
    return get_settings().upload_dir.resolve()


def resolve_user_file(raw_path: str, user_id: int) -> Path:
    """Resolve a stored path and prove it stays inside this student's folder.

    Rejects absolute paths outside the upload directory, ``..`` traversal, and
    files that live under another student's directory.
    """
    if not raw_path or not str(raw_path).strip():
        raise AgentValidationError("A file path is required.")

    base = upload_base_dir()
    user_root = (base / str(user_id)).resolve()

    candidate = Path(str(raw_path))
    if not candidate.is_absolute():
        candidate = user_root / candidate
    resolved = candidate.resolve()

    if not resolved.is_relative_to(base):
        raise AgentValidationError(
            "Refusing to access a file outside the permitted upload directory."
        )
    if not resolved.is_relative_to(user_root):
        raise AgentValidationError(
            "Refusing to access a file that belongs to another student."
        )
    return resolved
