"""Notes, flashcards, quiz attempt, planner, progress, agent tests."""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_generate_notes(client: AsyncClient, auth_headers):
    resp = await client.post("/api/notes/generate", headers=auth_headers, json={
        "source_text": "machine learning basics",
        "style": "concise",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["title"] == "Concise Notes"
    assert data["style"] == "concise"
    assert "Stub" in data["content"]


@pytest.mark.asyncio
async def test_list_notes(client: AsyncClient, auth_headers):
    for style in ("concise", "detailed", "exam_focused"):
        await client.post("/api/notes/generate", headers=auth_headers, json={
            "source_text": "x", "style": style,
        })
    resp = await client.get("/api/notes", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] == 3


@pytest.mark.asyncio
async def test_generate_flashcards(client: AsyncClient, auth_headers):
    resp = await client.post("/api/flashcards/generate", headers=auth_headers, json={"count": 12})
    assert resp.status_code == 201
    assert resp.json()["card_count"] == 12
    set_id = resp.json()["id"]

    # Get detail (includes flashcards)
    resp = await client.get(f"/api/flashcards/sets/{set_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()["flashcards"]) == 12


@pytest.mark.asyncio
async def test_flashcard_review_updates_box_and_date(client: AsyncClient, auth_headers):
    # Make one card
    set_resp = await client.post("/api/flashcards/generate", headers=auth_headers, json={"count": 1})
    set_id = set_resp.json()["id"]
    cards = (await client.get(f"/api/flashcards/sets/{set_id}", headers=auth_headers)).json()["flashcards"]
    card_id = cards[0]["id"]

    # Remembered
    resp = await client.post(f"/api/flashcards/{card_id}/review", headers=auth_headers, json={"remembered": True})
    assert resp.status_code == 200
    assert resp.json()["box"] == 2
    # next_review_date should be today + 3 days (interval for box 2)
    from datetime import datetime, timedelta, timezone
    expected = (datetime.now(timezone.utc).date() + timedelta(days=3)).isoformat()
    assert resp.json()["next_review_date"] == expected

    # Forgot → box drops
    resp = await client.post(f"/api/flashcards/{card_id}/review", headers=auth_headers, json={"remembered": False})
    assert resp.status_code == 200
    assert resp.json()["box"] == 1


@pytest.mark.asyncio
async def test_generate_and_take_quiz(client: AsyncClient, auth_headers):
    gen = await client.post("/api/quizzes/generate", headers=auth_headers, json={
        "num_questions": 3, "difficulty": "medium",
    })
    assert gen.status_code == 201
    quiz_id = gen.json()["id"]

    quiz = await client.get(f"/api/quizzes/{quiz_id}", headers=auth_headers)
    questions = quiz.json()["questions"]
    assert len(questions) == 3

    # Answer all correctly → 100%
    answers = {q["question_index"]: q["correct_answer"] for q in questions}
    attempt = await client.post(f"/api/quizzes/{quiz_id}/attempt", headers=auth_headers, json={"answers": answers})
    assert attempt.status_code == 200
    assert attempt.json()["score_percentage"] == 100.0
    assert len(attempt.json()["per_question_results"]) == 3

    # List attempts
    lst = await client.get("/api/quizzes/attempts", headers=auth_headers)
    assert lst.status_code == 200
    assert lst.json()["meta"]["total"] == 1


@pytest.mark.asyncio
async def test_quiz_attempt_updates_progress_dashboard(client: AsyncClient, auth_headers):
    # Initial dashboard should be empty
    before = await client.get("/api/progress/dashboard", headers=auth_headers)
    assert before.json()["avg_quiz_score"] == 0.0

    # Take a quiz
    gen = await client.post("/api/quizzes/generate", headers=auth_headers, json={"num_questions": 2})
    quiz_id = gen.json()["id"]
    q = await client.get(f"/api/quizzes/{quiz_id}", headers=auth_headers)
    answers = {item["question_index"]: item["correct_answer"] for item in q.json()["questions"]}
    await client.post(f"/api/quizzes/{quiz_id}/attempt", headers=auth_headers, json={"answers": answers})

    after = await client.get("/api/progress/dashboard", headers=auth_headers)
    assert after.json()["avg_quiz_score"] == 100.0  # we answered correctly
    assert len(after.json()["mastery_trend"]) >= 1


@pytest.mark.asyncio
async def test_planner_upsert_and_tasks(client: AsyncClient, auth_headers):
    import datetime as dt
    future = (dt.date.today() + dt.timedelta(days=30)).isoformat()
    resp = await client.post("/api/planner/exams", headers=auth_headers, json={
        "exams": [{"exam_date": future, "course_name": "BIO101", "difficulty": 4}]
    })
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["course_name"] == "BIO101"

    # Today's tasks — may or may not have tasks (plan starts today)
    tasks = await client.get("/api/planner/today", headers=auth_headers)
    assert tasks.status_code == 200


@pytest.mark.asyncio
async def test_agent_tutor_stub(client: AsyncClient, auth_headers):
    resp = await client.post("/api/agent/tutor", headers=auth_headers, json={"message": "explain AI"})
    assert resp.status_code == 200
    assert len(resp.json()["response"]) > 0
    assert "follow_up_question" in resp.json()
    assert "conversation_id" in resp.json()


@pytest.mark.asyncio
async def test_agent_skills_list(client: AsyncClient, auth_headers):
    resp = await client.get("/api/agent/skills", headers=auth_headers)
    assert resp.status_code == 200
    skill_names = [s["name"] for s in resp.json()]
    for expected in ("homework_helper", "ai_notes", "flashcards", "test_prep", "study_planner", "ai_tutor"):
        assert expected in skill_names


@pytest.mark.asyncio
async def test_agent_logs_recorded(client: AsyncClient, auth_headers):
    # Do a tutor call (which writes to agent_execution_logs)
    await client.post("/api/agent/tutor", headers=auth_headers, json={"message": "hi"})
    resp = await client.get("/api/logs/agent", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] >= 1


@pytest.mark.asyncio
async def test_user_data_isolated(client: AsyncClient):
    """Two different authenticated users see completely separate records."""
    import uuid as _u

    async def register_and_login(email: str):
        await client.post("/api/auth/register", json={"email": email, "password": "pw123456"})
        token = (await client.post("/api/auth/login", json={"email": email, "password": "pw123456"})).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    h1 = await register_and_login(f"iso_a_{_u.uuid4().hex[:6]}@example.com")
    h2 = await register_and_login(f"iso_b_{_u.uuid4().hex[:6]}@example.com")

    # User A creates notes
    await client.post("/api/notes/generate", headers=h1, json={"source_text": "A's notes", "style": "concise"})
    await client.post("/api/notes/generate", headers=h1, json={"source_text": "A's notes 2", "style": "detailed"})

    # User B also creates notes
    await client.post("/api/notes/generate", headers=h2, json={"source_text": "B's notes", "style": "concise"})

    # User A sees 2, User B sees 1
    a_list = await client.get("/api/notes", headers=h1)
    b_list = await client.get("/api/notes", headers=h2)
    assert a_list.json()["meta"]["total"] == 2
    assert b_list.json()["meta"]["total"] == 1

    # Progress dashboard sizes match per user
    a_prog = await client.get("/api/progress/dashboard", headers=h1)
    b_prog = await client.get("/api/progress/dashboard", headers=h2)
    # Avg quiz scores should be independent
    assert a_prog.json()["avg_quiz_score"] == 0.0  # no quizzes taken
    assert b_prog.json()["avg_quiz_score"] == 0.0
