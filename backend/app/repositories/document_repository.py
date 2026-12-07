"""Document repository — upload metadata only. PDF text extraction is out of scope for Step 3."""
from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import DocumentChunk, StudyDocument


class DocumentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        user_id: int,
        filename: str,
        stored_path: str,
        file_size_bytes: int,
        mime_type: str,
        course_tag: str = "",
        topic_tags: str = "",
    ) -> StudyDocument:
        doc = StudyDocument(
            user_id=user_id,
            filename=filename,
            stored_path=stored_path,
            file_size_bytes=file_size_bytes,
            mime_type=mime_type,
            course_tag=course_tag,
            topic_tags=topic_tags,
        )
        self.db.add(doc)
        await self.db.flush()
        return doc

    async def list_for_user(
        self,
        user_id: int,
        *,
        course_tag: str | None = None,
        q: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[StudyDocument], int]:
        stmt = select(StudyDocument).where(StudyDocument.user_id == user_id)
        if course_tag:
            stmt = stmt.where(StudyDocument.course_tag == course_tag)
        if q and q.strip():
            # Server-side keyword search across the fields the UI exposes.
            pattern = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    StudyDocument.filename.ilike(pattern),
                    StudyDocument.course_tag.ilike(pattern),
                    StudyDocument.topic_tags.ilike(pattern),
                )
            )

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one() or 0

        stmt = stmt.order_by(StudyDocument.created_at.desc()).offset(
            (page - 1) * page_size
        ).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_id(self, doc_id: int, user_id: int | None = None) -> StudyDocument | None:
        stmt = select(StudyDocument).where(StudyDocument.id == doc_id)
        if user_id is not None:
            stmt = stmt.where(StudyDocument.user_id == user_id)
        stmt = stmt.options(selectinload(StudyDocument.chunks))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(
        self,
        doc: StudyDocument,
        *,
        course_tag: str | None = None,
        topic_tags: str | None = None,
    ) -> StudyDocument:
        if course_tag is not None:
            doc.course_tag = course_tag
        if topic_tags is not None:
            doc.topic_tags = topic_tags
        return doc

    async def delete(self, doc: StudyDocument) -> None:
        # Cascade deletes chunks + children via SQLAlchemy cascade.
        await self.db.delete(doc)

    async def count_for_user(self, user_id: int) -> int:
        stmt = select(func.count()).select_from(
            select(StudyDocument).where(StudyDocument.user_id == user_id).subquery()
        )
        return (await self.db.execute(stmt)).scalar_one() or 0

    # ---- chunks ----
    async def add_chunk(self, *, document_id: int, user_id: int, chunk_index: int, content: str) -> DocumentChunk:
        chunk = DocumentChunk(
            document_id=document_id,
            user_id=user_id,
            chunk_index=chunk_index,
            content=content,
        )
        self.db.add(chunk)
        await self.db.flush()
        return chunk
