"""Document upload validation, CRUD, and user-isolation tests."""
from __future__ import annotations

import io
import pytest
from httpx import AsyncClient


def _make_file(filename: str, content: bytes) -> tuple[str, bytes, str]:
    ext = filename.rsplit(".", 1)[-1]
    mime_map = {"txt": "text/plain", "md": "text/markdown", "pdf": "application/pdf"}
    return filename, io.BytesIO(content), mime_map.get(ext, "application/octet-stream")


@pytest.mark.asyncio
async def test_upload_txt_success(client: AsyncClient, auth_headers):
    files = {"file": _make_file("chapter1.txt", b"Hello world of StudyX")}
    data = {"course_tag": "CS101"}
    resp = await client.post("/api/documents", headers=auth_headers, files=files, data=data)
    assert resp.status_code == 201
    doc = resp.json()
    assert doc["filename"] == "chapter1.txt"
    assert doc["course_tag"] == "CS101"
    assert doc["file_size_bytes"] > 0
    assert "id" in doc


@pytest.mark.asyncio
async def test_upload_md_success(client: AsyncClient, auth_headers):
    files = {"file": _make_file("notes.md", b"# Study Notes\n- bullet one")}
    resp = await client.post("/api/documents", headers=auth_headers, files=files)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_upload_pdf_success(client: AsyncClient, auth_headers):
    # Minimal PDF header is enough for our validation; we don't parse content in Step 3.
    fake_pdf = b"%PDF-1.4 %fake"
    files = {"file": ("lec.pdf", io.BytesIO(fake_pdf), "application/pdf")}
    resp = await client.post("/api/documents", headers=auth_headers, files=files)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_upload_unsupported_type_rejected(client: AsyncClient, auth_headers):
    files = {"file": ("hack.exe", io.BytesIO(b"MZ\x90\x00"), "application/octet-stream")}
    resp = await client.post("/api/documents", headers=auth_headers, files=files)
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "DOC_INVALID_TYPE"


@pytest.mark.asyncio
async def test_upload_no_file_422(client: AsyncClient, auth_headers):
    resp = await client.post("/api/documents", headers=auth_headers, data={"course_tag": "CS101"})
    assert resp.status_code in (400, 422)


@pytest.mark.asyncio
async def test_list_documents_returns_only_my_own(client: AsyncClient, auth_headers):
    # Upload two docs as user A
    for _ in range(2):
        files = {"file": _make_file("doc.txt", b"content")}
        await client.post("/api/documents", headers=auth_headers, files=files)

    resp = await client.get("/api/documents", headers=auth_headers)
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 2
    # All docs belong to authenticated user
    user_id = resp.json()["items"][0]["user_id"]
    for doc in items:
        assert doc["user_id"] == user_id


@pytest.mark.asyncio
async def test_delete_document(client: AsyncClient, auth_headers):
    files = {"file": _make_file("toBeDeleted.txt", b"bye")}
    resp = await client.post("/api/documents", headers=auth_headers, files=files)
    doc_id = resp.json()["id"]

    resp = await client.delete(f"/api/documents/{doc_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["deleted"] is True

    resp = await client.get(f"/api/documents/{doc_id}", headers=auth_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_nonexistent_document_404(client: AsyncClient, auth_headers):
    resp = await client.delete("/api/documents/99999", headers=auth_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cannot_access_other_users_document(client: AsyncClient, auth_headers):
    # Upload doc as this user
    files = {"file": _make_file("mine.txt", b"mine mine mine")}
    resp = await client.post("/api/documents", headers=auth_headers, files=files)
    doc_id = resp.json()["id"]

    # Register + login a second user — use /auth/register + /auth/login inline
    import uuid as _u
    other_email = f"other_{_u.uuid4().hex[:8]}@example.com"
    await client.post("/api/auth/register", json={
        "email": other_email, "password": "secret123",
    })
    other_token = (await client.post("/api/auth/login", json={
        "email": other_email, "password": "secret123",
    })).json()["access_token"]
    other_headers = {"Authorization": f"Bearer {other_token}"}

    # Second user should NOT be able to read the first user's doc.
    # We return 403 (forbidden) when the resource exists but belongs to someone else —
    # this is the safer security posture vs. a 404 that would leak existence.
    resp = await client.get(f"/api/documents/{doc_id}", headers=other_headers)
    assert resp.status_code == 403
