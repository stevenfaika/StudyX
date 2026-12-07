"""Step 8 end-to-end integration check against a running StudyX backend.

This script is deliberately NOT named ``test_*.py`` so pytest does not collect
it. Run it against a backend started with a dedicated database, for example::

    $env:DATABASE_URL='sqlite+aiosqlite:///./data/step8_e2e.db'
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8124
    python tests/e2e_step8.py

It exercises the real HTTP API (no mocks) and prints PASS/FAIL for each check.
"""

from __future__ import annotations

import io
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

import httpx

BASE_URL = os.environ.get("STUDYX_E2E_BASE_URL", "http://127.0.0.1:8124")

results: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    results.append((name, condition, detail))
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))


def make_pdf(text: str) -> bytes:
    import fitz  # PyMuPDF, already a backend dependency

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def main() -> int:
    stamp = int(time.time())
    email_a = f"step8.a.{stamp}@example.com"
    email_b = f"step8.b.{stamp}@example.com"
    password = "secret123"
    client = httpx.Client(base_url=BASE_URL, timeout=180.0)

    # ------------------------------------------------------------------
    # 0. Health + CORS preflight
    # ------------------------------------------------------------------
    health = client.get("/api/health")
    check("health endpoint", health.status_code == 200, health.text[:120])

    preflight = client.options(
        "/api/v1/agent/chat",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    check(
        "CORS preflight allows the configured frontend origin",
        preflight.status_code in (200, 204)
        and preflight.headers.get("access-control-allow-origin") == "http://localhost:5173",
        f"status={preflight.status_code} origin={preflight.headers.get('access-control-allow-origin')}",
    )

    # ------------------------------------------------------------------
    # 1. Register + profile + auth negatives
    # ------------------------------------------------------------------
    register = client.post(
        "/api/auth/register",
        json={"email": email_a, "password": password, "display_name": "Step Eight A"},
    )
    check("register student A", register.status_code == 201, register.text[:160])
    token_a = register.json().get("access_token", "")
    check("registration returns a bearer token", bool(token_a), token_a[:24] + "...")
    auth_a = {"Authorization": f"Bearer {token_a}"}

    me = client.get("/api/users/me", headers=auth_a)
    profile = me.json() if me.status_code == 200 else {}
    check(
        "GET /api/users/me returns the profile",
        me.status_code == 200 and profile.get("user", {}).get("email") == email_a,
        f"status={me.status_code}",
    )

    bad_login = client.post(
        "/api/auth/login", json={"email": email_a, "password": "wrong-password"}
    )
    check(
        "invalid login is rejected with 401",
        bad_login.status_code == 401,
        bad_login.json().get("detail", ""),
    )

    no_token = client.get("/api/users/me")
    check("unauthorized request without a token is rejected", no_token.status_code == 401)

    # Expired token generated with the application's own helper.
    sys.path.insert(0, os.getcwd())
    from app.core.security import create_access_token  # noqa: E402

    user_id_a = profile.get("user", {}).get("id")
    expired = create_access_token(user_id_a, expires_delta=timedelta(seconds=-30))
    expired_resp = client.get("/api/users/me", headers={"Authorization": f"Bearer {expired}"})
    check("expired token is rejected with 401", expired_resp.status_code == 401)

    # ------------------------------------------------------------------
    # 2. Empty state for a fresh account
    # ------------------------------------------------------------------
    empty_docs = client.get("/api/documents", headers=auth_a).json()
    empty_notes = client.get("/api/notes", headers=auth_a).json()
    empty_dash = client.get("/api/progress/dashboard", headers=auth_a).json()
    check(
        "new account returns empty lists and zeroed dashboard",
        empty_docs.get("meta", {}).get("total") == 0
        and empty_notes.get("meta", {}).get("total") == 0
        and empty_dash.get("avg_quiz_score") == 0.0,
        f"documents={empty_docs.get('meta', {}).get('total')} notes={empty_notes.get('meta', {}).get('total')}",
    )

    # ------------------------------------------------------------------
    # 3. AI Study Assistant
    # ------------------------------------------------------------------
    chat = client.post(
        "/api/v1/agent/chat",
        headers=auth_a,
        json={"message": "Explain photosynthesis briefly."},
    )
    chat_body = chat.json() if chat.status_code == 200 else {}
    check(
        "agent chat returns a real response with intent/skill/provider",
        chat.status_code == 200
        and bool(chat_body.get("response"))
        and bool(chat_body.get("intent"))
        and bool(chat_body.get("provider")),
        f"intent={chat_body.get('intent')} skill={chat_body.get('selected_skill')} provider={chat_body.get('provider')}",
    )
    check(
        "agent response reports the authenticated user only through the token",
        "user_id" not in (chat_body.get("response") or "").lower(),
    )

    # ------------------------------------------------------------------
    # 4. Notes generation + listing + update
    # ------------------------------------------------------------------
    note_source = (
        "Photosynthesis converts light energy into chemical energy. "
        "Chlorophyll absorbs light in the chloroplast. Carbon dioxide and water "
        "are used to produce glucose and oxygen."
    )
    notes_agent = client.post(
        "/api/v1/agent/chat",
        headers=auth_a,
        json={
            "message": "Generate study notes about photosynthesis.",
            "options": {
                "source_text": note_source,
                "topic": "Photosynthesis",
                "title": "Step 8 Photosynthesis",
            },
        },
    )
    notes_list = client.get("/api/notes", headers=auth_a).json()
    note_items = notes_list.get("items", [])
    check(
        "notes are generated and persisted",
        notes_agent.status_code == 200 and len(note_items) >= 1,
        f"status={notes_agent.status_code} notes={len(note_items)}",
    )
    note_id = note_items[0]["id"] if note_items else None
    if note_id:
        updated_note = client.put(
            f"/api/notes/{note_id}",
            headers=auth_a,
            json={"title": "Step 8 Photosynthesis (edited)"},
        )
        check(
            "saved note can be updated",
            updated_note.status_code == 200
            and updated_note.json().get("title", "").endswith("(edited)"),
        )

    # ------------------------------------------------------------------
    # 5. Document upload, search, download, invalid uploads
    # ------------------------------------------------------------------
    pdf_bytes = make_pdf(
        "Cell biology: mitochondria produce ATP through cellular respiration. "
        "The nucleus stores genetic information and ribosomes synthesize proteins."
    )
    upload = client.post(
        "/api/documents",
        headers=auth_a,
        data={"course_tag": "BIO-201"},
        files={"file": ("step8-biology.pdf", pdf_bytes, "application/pdf")},
    )
    check("PDF upload succeeds", upload.status_code == 201, upload.text[:160])
    document = upload.json() if upload.status_code == 201 else {}
    document_id = document.get("id")

    if document_id:
        download = client.get(f"/api/documents/{document_id}/file", headers=auth_a)
        check(
            "authenticated document download returns the stored file",
            download.status_code == 200 and download.content == pdf_bytes,
            f"status={download.status_code} bytes={len(download.content)}",
        )

    search_hit = client.get(
        "/api/documents", headers=auth_a, params={"q": "BIO-201"}
    ).json()
    search_miss = client.get(
        "/api/documents", headers=auth_a, params={"q": "no-such-course"}
    ).json()
    check(
        "server-side document search filters by course tag",
        search_hit.get("meta", {}).get("total") == 1
        and search_miss.get("meta", {}).get("total") == 0,
        f"hit={search_hit.get('meta', {}).get('total')} miss={search_miss.get('meta', {}).get('total')}",
    )

    bad_type = client.post(
        "/api/documents",
        headers=auth_a,
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    check(
        "unsupported upload type is rejected",
        bad_type.status_code == 400,
        bad_type.json().get("detail", ""),
    )

    too_large = client.post(
        "/api/documents",
        headers=auth_a,
        data={"course_tag": "BIO-201"},
        files={"file": ("huge.txt", b"x" * (21 * 1024 * 1024), "text/plain")},
    )
    check(
        "oversized upload is rejected",
        too_large.status_code == 400,
        too_large.json().get("detail", ""),
    )

    # ------------------------------------------------------------------
    # 6. Flashcards: generate, read, update, delete card
    # ------------------------------------------------------------------
    flash_source = (
        "Mitochondria are organelles that generate most of the chemical energy "
        "needed to power the cell's biochemical reactions. The nucleus contains "
        "most of the cell's genetic material and coordinates activities."
    )
    flash_agent = client.post(
        "/api/v1/agent/chat",
        headers=auth_a,
        json={
            "message": "Create flashcards about cell organelles.",
            "options": {
                "source_text": flash_source,
                "topic": "Cell organelles",
                "title": "Step 8 Cell deck",
                "count": 4,
            },
        },
    )
    sets = client.get("/api/flashcards/sets", headers=auth_a).json()
    set_items = sets.get("items", [])
    check(
        "flashcards are generated and persisted",
        flash_agent.status_code == 200 and len(set_items) >= 1,
        f"status={flash_agent.status_code} sets={len(set_items)}",
    )

    set_id = set_items[0]["id"] if set_items else None
    cards: list[dict] = []
    if set_id:
        detail = client.get(f"/api/flashcards/sets/{set_id}", headers=auth_a)
        cards = detail.json().get("flashcards", []) if detail.status_code == 200 else []
        check("flashcard set detail returns its cards", detail.status_code == 200 and len(cards) >= 1)

    if cards:
        card_id = cards[0]["id"]
        edited = client.patch(
            f"/api/flashcards/{card_id}",
            headers=auth_a,
            json={"front_text": "Edited front", "back_text": "Edited back"},
        )
        check(
            "flashcard can be updated",
            edited.status_code == 200
            and edited.json().get("front_text") == "Edited front",
        )

        reviewed = client.post(
            f"/api/flashcards/{card_id}/review",
            headers=auth_a,
            json={"remembered": True},
        )
        check(
            "flashcard review updates the SRS box",
            reviewed.status_code == 200 and reviewed.json().get("box", 1) >= 2,
            f"box={reviewed.json().get('box')}",
        )

        deleted_card = client.delete(f"/api/flashcards/{card_id}", headers=auth_a)
        remaining = client.get(f"/api/flashcards/sets/{set_id}", headers=auth_a)
        remaining_cards = remaining.json().get("flashcards", []) if remaining.status_code == 200 else []
        check(
            "flashcard can be deleted",
            deleted_card.status_code == 200 and len(remaining_cards) == len(cards) - 1,
            f"before={len(cards)} after={len(remaining_cards)}",
        )

    # ------------------------------------------------------------------
    # 7. Quiz generation, retrieval, submission, history
    # ------------------------------------------------------------------
    quiz_source = (
        "Linear equations can be solved by isolating the variable. Add or subtract "
        "the same value on both sides, then multiply or divide both sides by the "
        "coefficient of the variable. Always verify the solution by substitution."
    )
    quiz_agent = client.post(
        "/api/v1/agent/chat",
        headers=auth_a,
        json={
            "message": "Create a practice test on linear equations.",
            "options": {
                "source_text": quiz_source,
                "topic": "Linear equations",
                "title": "Step 8 Algebra quiz",
                "count": 3,
                "difficulty": "medium",
                "question_types": ["multiple_choice", "true_false", "short_answer"],
            },
        },
    )
    quizzes = client.get("/api/quizzes", headers=auth_a).json()
    quiz_items = quizzes.get("items", [])
    check(
        "quiz is generated and persisted",
        quiz_agent.status_code == 200 and len(quiz_items) >= 1,
        f"status={quiz_agent.status_code} quizzes={len(quiz_items)}",
    )

    quiz_id = quiz_items[0]["id"] if quiz_items else None
    if quiz_id:
        quiz_detail = client.get(f"/api/quizzes/{quiz_id}", headers=auth_a)
        questions = quiz_detail.json().get("questions", []) if quiz_detail.status_code == 200 else []
        check(
            "quiz questions are retrievable and include answer keys",
            quiz_detail.status_code == 200
            and len(questions) >= 1
            and all("correct_answer" in q for q in questions),
        )

        answers = {str(q["question_index"]): "0" for q in questions}
        attempt = client.post(
            f"/api/quizzes/{quiz_id}/attempt",
            headers=auth_a,
            json={"answers": answers, "duration_seconds": 45},
        )
        attempt_body = attempt.json() if attempt.status_code == 200 else {}
        check(
            "quiz answers are graded and the attempt is saved",
            attempt.status_code == 200
            and isinstance(attempt_body.get("score_percentage"), (int, float))
            and attempt_body.get("id") is not None,
            f"score={attempt_body.get('score_percentage')}%",
        )
        attempts = client.get("/api/quizzes/attempts", headers=auth_a).json()
        check(
            "quiz attempt history is listed",
            attempts.get("meta", {}).get("total", 0) >= 1,
            f"total={attempts.get('meta', {}).get('total')}",
        )

    # ------------------------------------------------------------------
    # 8. Study plan, complete + delete tasks
    # ------------------------------------------------------------------
    deadline = (date.today() + timedelta(days=7)).isoformat()
    plan_agent = client.post(
        "/api/v1/agent/chat",
        headers=auth_a,
        json={
            "message": "Create a study plan for Biology and Chemistry.",
            "options": {
                "subjects": ["Biology", "Chemistry"],
                "deadline": deadline,
                "daily_hours": 2,
                "difficulty": 3,
                "goal": "Step 8 integration check",
            },
        },
    )
    week = client.get("/api/planner/week", headers=auth_a).json()
    tasks = [task for day in week.values() for task in day]
    check(
        "study plan creates real tasks",
        plan_agent.status_code == 200 and len(tasks) >= 1,
        f"status={plan_agent.status_code} tasks={len(tasks)}",
    )

    if tasks:
        first = tasks[0]
        completed = client.patch(
            f"/api/planner/tasks/{first['id']}",
            headers=auth_a,
            json={"status": "completed"},
        )
        check(
            "study task can be marked completed",
            completed.status_code == 200 and completed.json().get("status") == "completed",
        )

    if len(tasks) >= 2:
        second = tasks[1]
        removed = client.delete(f"/api/planner/tasks/{second['id']}", headers=auth_a)
        after_week = client.get("/api/planner/week", headers=auth_a).json()
        ids_after = {task["id"] for day in after_week.values() for task in day}
        check(
            "study task can be deleted",
            removed.status_code == 200 and second["id"] not in ids_after,
        )

    # ------------------------------------------------------------------
    # 9. Progress analysis reflects real activity
    # ------------------------------------------------------------------
    topics = client.get("/api/progress/topics", headers=auth_a).json()
    dashboard = client.get("/api/progress/dashboard", headers=auth_a).json()
    check(
        "progress topics reflect graded quiz activity",
        isinstance(topics, list) and len(topics) >= 1,
        f"topics={len(topics)}",
    )
    check(
        "progress dashboard reports real aggregates",
        "avg_quiz_score" in dashboard and "mastery_trend" in dashboard,
        f"avg_quiz_score={dashboard.get('avg_quiz_score')}",
    )

    # ------------------------------------------------------------------
    # 10. Cross-user isolation (+ backend unavailable)
    # ------------------------------------------------------------------
    register_b = client.post(
        "/api/auth/register",
        json={"email": email_b, "password": password, "display_name": "Step Eight B"},
    )
    token_b = register_b.json().get("access_token", "")
    auth_b = {"Authorization": f"Bearer {token_b}"}
    check("register second student", register_b.status_code == 201)

    if document_id:
        foreign_doc = client.get(f"/api/documents/{document_id}", headers=auth_b)
        check(
            "student B cannot read student A's document",
            foreign_doc.status_code in (403, 404),
            f"status={foreign_doc.status_code}",
        )
    if note_id:
        foreign_note = client.get(f"/api/notes/{note_id}", headers=auth_b)
        check(
            "student B cannot read student A's note",
            foreign_note.status_code == 404,
            f"status={foreign_note.status_code}",
        )
    if set_id:
        foreign_set = client.get(f"/api/flashcards/sets/{set_id}", headers=auth_b)
        check(
            "student B cannot read student A's flashcard set",
            foreign_set.status_code == 404,
            f"status={foreign_set.status_code}",
        )
    if quiz_id:
        foreign_quiz = client.get(f"/api/quizzes/{quiz_id}", headers=auth_b)
        check(
            "student B cannot read student A's quiz",
            foreign_quiz.status_code == 404,
            f"status={foreign_quiz.status_code}",
        )

    empty_b = client.get("/api/documents", headers=auth_b).json()
    check(
        "student B sees an empty workspace (no leakage)",
        empty_b.get("meta", {}).get("total") == 0,
        f"total={empty_b.get('meta', {}).get('total')}",
    )

    try:
        offline = httpx.get("http://127.0.0.1:59999/api/health", timeout=2.0)
        check("backend-unavailable probe fails as expected", False, f"unexpected {offline.status_code}")
    except httpx.TransportError as exc:
        check("backend-unavailable probe raises a network error", True, type(exc).__name__)

    # Logout on the client is token removal; the API remains stateless.
    after_logout = client.get("/api/users/me")
    check("requests without a token after logout are rejected", after_logout.status_code == 401)

    client.close()

    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed
    print(f"\nSUMMARY: {passed} passed, {failed} failed, {len(results)} checks")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
