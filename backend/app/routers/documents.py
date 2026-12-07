"""Document router — upload, list, get, delete, tag update."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models import User
from app.routers.deps import get_current_user
from app.schemas.resource import DocumentResponse, DocumentUpdateRequest
from app.services.document_service import DocumentService

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    course_tag: str = Form(default=""),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await DocumentService(db).upload(user_id=current_user.id, file=file, course_tag=course_tag)


@router.get("")
async def list_documents(
    course_tag: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await DocumentService(db).list(
        user_id=current_user.id, course_tag=course_tag, q=q, page=page, page_size=page_size
    )


@router.get("/{doc_id}")
async def get_document(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await DocumentService(db).get(user_id=current_user.id, doc_id=doc_id)


@router.get("/{doc_id}/file")
async def download_document_file(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = await DocumentService(db).get_owned_model(user_id=current_user.id, doc_id=doc_id)
    return FileResponse(path=doc.stored_path, filename=doc.filename, media_type=doc.mime_type)


@router.patch("/{doc_id}", response_model=DocumentResponse)
async def update_document(
    doc_id: int,
    body: DocumentUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await DocumentService(db).update_tags(
        user_id=current_user.id,
        doc_id=doc_id,
        course_tag=body.course_tag,
        topic_tags=body.topic_tags,
    )


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await DocumentService(db).delete(user_id=current_user.id, doc_id=doc_id)
    return {"deleted": True, "id": doc_id}
