"""Execution context shared by harness scenarios.

A context owns one isolated database and one orchestrator (real registries).
Scenarios use ``session()``, ``create_user()`` and ``api_client()`` so every
test operates on real application code without touching production data.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.agent.orchestrator import AgentOrchestrator
from app.agent.prompt_manager import PromptManager
from app.agent.providers.base import LLMProvider
from app.agent.tool_registry import ToolRegistry
from app.harness.assertions import Checks
from app.harness.configuration import HarnessConfig
from app.harness.models import ScenarioResult, Status
from app.harness.scenario_registry import RegisteredScenario
from app.models import DocumentChunk, StudyDocument, User
from app.repositories.user_repository import UserRepository


@dataclass
class HarnessContext:
    """Everything a scenario needs plus small, honest builder helpers."""

    config: HarnessConfig
    provider: LLMProvider
    prompt_manager: PromptManager
    tool_registry: ToolRegistry
    orchestrator: AgentOrchestrator
    session_factory: async_sessionmaker[AsyncSession]
    engine: AsyncEngine
    database_path: Path
    provider_note: str = ""
    scenario: RegisteredScenario | None = field(default=None, repr=False)
    _user_seq: int = field(default=0, repr=False)

    # ------------------------------------------------------------------
    # Sessions / users
    # ------------------------------------------------------------------
    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """A committed, isolated session. Exceptions roll everything back."""
        async with self.session_factory() as db:
            try:
                yield db
                await db.commit()
            except Exception:
                await db.rollback()
                raise

    async def create_user(
        self,
        db: AsyncSession,
        *,
        email: str | None = None,
        password: str = "HarnessPass123!",
        display_name: str = "Harness Student",
    ) -> User:
        """Create a fresh, unique student inside the harness database."""
        self._user_seq += 1
        address = email or f"harness_{self._user_seq:03d}_{Path(self.database_path).stem}@example.test"
        from app.core.security import hash_password

        return await UserRepository(db).create(
            email=address,
            hashed_password=hash_password(password),
            display_name=display_name,
        )

    async def create_document(
        self,
        db: AsyncSession,
        user_id: int,
        text: str,
        *,
        filename: str = "study-notes.txt",
        course_tag: str = "Biology",
    ) -> StudyDocument:
        """Persist a document + one chunk so document-based skills can run."""
        document = StudyDocument(
            user_id=user_id,
            filename=filename,
            stored_path=f"{user_id}/{filename}",
            file_size_bytes=len(text.encode("utf-8")),
            mime_type="text/plain",
            course_tag=course_tag,
            topic_tags="",
            word_count=len(text.split()),
        )
        db.add(document)
        await db.flush()
        db.add(
            DocumentChunk(
                document_id=document.id,
                user_id=user_id,
                chunk_index=0,
                content=text,
            )
        )
        await db.flush()
        return document

    # ------------------------------------------------------------------
    # API access (ASGI, dependency override → isolated DB)
    # ------------------------------------------------------------------
    @asynccontextmanager
    async def api_client(self) -> AsyncIterator["object"]:
        """httpx client wired to the FastAPI app and the harness database."""
        from httpx import ASGITransport, AsyncClient

        from app.database.connection import get_db
        from app.main import app as fastapi_app

        async def _override_get_db():
            async with self.session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        fastapi_app.dependency_overrides[get_db] = _override_get_db
        try:
            transport = ASGITransport(app=fastapi_app)
            async with AsyncClient(transport=transport, base_url="http://harness.test") as client:
                yield client
        finally:
            fastapi_app.dependency_overrides.pop(get_db, None)

    # ------------------------------------------------------------------
    # Result construction
    # ------------------------------------------------------------------
    def result(
        self,
        checks: Checks | None = None,
        *,
        actual: str = "",
        status: Status | None = None,
        error: str | None = None,
        skip_reason: str | None = None,
    ) -> ScenarioResult:
        """Build a ScenarioResult using the registered scenario metadata."""
        scenario = self.scenario
        if scenario is None:
            raise RuntimeError("HarnessContext.scenario was not set by the runner.")
        if skip_reason:
            resolved = Status.SKIPPED
        elif status is not None:
            resolved = status
        elif checks is not None and checks.all_passed:
            resolved = Status.PASSED
        else:
            resolved = Status.FAILED
        return ScenarioResult(
            scenario_id=scenario.id,
            name=scenario.name,
            category=scenario.category,
            description=scenario.description,
            expected=scenario.expected,
            actual=actual,
            status=resolved.value,
            assertions=list(checks.items) if checks else [],
            error=error,
            skip_reason=skip_reason,
            tags=list(scenario.tags),
        )


__all__ = ["HarnessContext"]
