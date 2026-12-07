"""Pydantic schemas for the memory API."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agent.memory.models import MemoryType
from app.agent.memory.policies import (
    MAX_MEMORY_CONTENT,
    MAX_MEMORY_SUBJECT,
    MAX_MEMORY_TAG_LENGTH,
)

MemoryTypeLiteral = Literal[
    "profile",
    "learning_preference",
    "academic_context",
    "interaction",
    "progress",
]


def _orm_config() -> ConfigDict:
    return ConfigDict(from_attributes=True)


class MemoryCreateRequest(BaseModel):
    memory_type: MemoryTypeLiteral = MemoryType.PROFILE.value
    content: str = Field(min_length=1, max_length=MAX_MEMORY_CONTENT)
    subject: str = Field(default="", max_length=MAX_MEMORY_SUBJECT)
    topic_tags: str = Field(default="", max_length=MAX_MEMORY_TAG_LENGTH)
    importance: float | None = Field(default=None, ge=0, le=5)


class MemoryUpdateRequest(BaseModel):
    content: str | None = Field(default=None, min_length=1, max_length=MAX_MEMORY_CONTENT)
    subject: str | None = Field(default=None, max_length=MAX_MEMORY_SUBJECT)
    topic_tags: str | None = Field(default=None, max_length=MAX_MEMORY_TAG_LENGTH)
    importance: float | None = Field(default=None, ge=0, le=5)
    enabled: bool | None = None


class MemoryResponse(BaseModel):
    model_config = _orm_config()

    id: int
    memory_type: str
    content: str
    subject: str
    topic_tags: str
    importance: float
    source: str
    enabled: bool
    created_at: datetime
    updated_at: datetime | None = None
    last_used_at: datetime | None = None


class MemorySettingsResponse(BaseModel):
    personalization_enabled: bool
    stored_memories: int
    max_memories: int


class MemorySettingsUpdateRequest(BaseModel):
    personalization_enabled: bool


class MemoryClearResponse(BaseModel):
    deleted: int
