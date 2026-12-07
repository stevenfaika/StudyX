"""Step 9 — memory and personalization subsystem.

The single memory store is the existing ``agent_memories`` table; this package
adds types, policies, retrieval ranking, consent handling and the API service.
"""
from app.agent.memory.manager import MemoryManager, should_remember_interaction
from app.agent.memory.models import AgentMemory, MemoryItem, MemoryType
from app.agent.memory.policies import (
    DEFAULT_IMPORTANCE,
    MAX_MEMORIES_PER_USER,
    MAX_MEMORY_CONTENT,
    MAX_RETRIEVAL_LIMIT,
    clamp_importance,
    relevance_score,
    tokenize,
    validate_content,
)
from app.agent.memory.repository import MemoryRepository
from app.agent.memory.schemas import (
    MemoryClearResponse,
    MemoryCreateRequest,
    MemoryResponse,
    MemorySettingsResponse,
    MemorySettingsUpdateRequest,
    MemoryUpdateRequest,
)
from app.agent.memory.service import MemoryService

__all__ = [
    "AgentMemory",
    "DEFAULT_IMPORTANCE",
    "MAX_MEMORIES_PER_USER",
    "MAX_MEMORY_CONTENT",
    "MAX_RETRIEVAL_LIMIT",
    "MemoryClearResponse",
    "MemoryCreateRequest",
    "MemoryItem",
    "MemoryManager",
    "MemoryRepository",
    "MemoryResponse",
    "MemoryService",
    "MemorySettingsResponse",
    "MemorySettingsUpdateRequest",
    "MemoryType",
    "MemoryUpdateRequest",
    "clamp_importance",
    "relevance_score",
    "should_remember_interaction",
    "tokenize",
    "validate_content",
]
