"""Regression scenarios — protect behaviour shipped in earlier steps."""
from __future__ import annotations

import uuid

from app.core.security import create_access_token
from app.harness.assertions import Checks
from app.harness.models import Category
from app.harness.scenario_registry import scenario


def _headers(user) -> dict[str, str]:
    token = create_access_token(user.id, extra={"email": user.email})
    return {"Authorization": f"Bearer {token}"}


@scenario(
    id="health_endpoint_regression",
    name="Health endpoint still responds",
    category=Category.REGRESSION,
    description="Step 1 health endpoint must keep working after later changes.",
    expected="HTTP 200 with the StudyX app name",
)
async def health_endpoint_regression(ctx):
    async with ctx.api_client() as client:
        response = await client.get("/api/health")
    checks = Checks()
    checks.equals("status_200", response.status_code, 200)
    checks.equals("app_name", response.json().get("app_name"), "StudyX")
    return ctx.result(checks, actual=f"status={response.status_code}")


@scenario(
    id="auth_register_login_regression",
    name="Registration and login still work",
    category=Category.REGRESSION,
    description="A new student can register and receive a login token.",
    expected="registration succeeds and login returns an access token",
)
async def auth_register_login_regression(ctx):
    email = f"harness_reg_{uuid.uuid4().hex[:8]}@example.com"
    password = "HarnessPass123!"
    async with ctx.api_client() as client:
        registered = await client.post(
            "/api/auth/register",
            json={"email": email, "password": password, "display_name": "Regression Student"},
        )
        logged_in = await client.post(
            "/api/auth/login", json={"email": email, "password": password}
        )
    checks = Checks()
    checks.equals("register_ok", registered.status_code in (200, 201), True)
    checks.equals("login_ok", logged_in.status_code, 200)
    checks.check("token_present", bool(logged_in.json().get("access_token")), "no token")
    return ctx.result(checks, actual=f"register={registered.status_code}, login={logged_in.status_code}")


@scenario(
    id="documents_upload_regression",
    name="Document upload and listing still work",
    category=Category.REGRESSION,
    description="A text document can be uploaded, listed, then deleted.",
    expected="upload 201, list contains the file, delete succeeds",
)
async def documents_upload_regression(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
    async with ctx.api_client() as client:
        uploaded = await client.post(
            "/api/documents",
            headers=_headers(user),
            files={"file": ("harness.txt", b"Harness regression study material.", "text/plain")},
            data={"course_tag": "Regression"},
        )
        document_id = uploaded.json().get("id")
        listed = await client.get("/api/documents", headers=_headers(user))
        deleted = await client.delete(
            f"/api/documents/{document_id}", headers=_headers(user)
        )
    checks = Checks()
    checks.equals("upload_201", uploaded.status_code, 201)
    checks.equals("listed_total", listed.json().get("meta", {}).get("total"), 1)
    checks.equals("delete_ok", deleted.status_code, 200)
    return ctx.result(checks, actual=f"upload={uploaded.status_code}, delete={deleted.status_code}")


@scenario(
    id="agent_chat_endpoint_regression",
    name="Agent chat endpoint still answers",
    category=Category.REGRESSION,
    description="POST /api/v1/agent/chat must return a completed agent response.",
    expected="HTTP 200 with success=True",
)
async def agent_chat_endpoint_regression(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
    async with ctx.api_client() as client:
        response = await client.post(
            "/api/v1/agent/chat",
            headers=_headers(user),
            json={"message": "Explain what a loop is in programming"},
        )
    payload = response.json()
    checks = Checks()
    checks.equals("status_200", response.status_code, 200)
    checks.check("success", payload.get("success") is True, f"status={payload.get('status')}")
    checks.equals("status_completed", payload.get("status"), "completed")
    return ctx.result(checks, actual=f"intent={payload.get('intent')}")


@scenario(
    id="memory_api_regression",
    name="Memory API CRUD still works",
    category=Category.REGRESSION,
    description="Create, list and delete a memory through the public API.",
    expected="create 201, list total 1, delete succeeds",
)
async def memory_api_regression(ctx):
    async with ctx.session() as db:
        user = await ctx.create_user(db)
    headers = _headers(user)
    async with ctx.api_client() as client:
        created = await client.post(
            "/api/v1/memory",
            headers=headers,
            json={"memory_type": "profile", "content": "Regression memory entry"},
        )
        memory_id = created.json().get("id")
        listing = await client.get("/api/v1/memory", headers=headers)
        deleted = await client.delete(f"/api/v1/memory/{memory_id}", headers=headers)
    checks = Checks()
    checks.equals("create_201", created.status_code, 201)
    checks.equals("list_total", listing.json().get("meta", {}).get("total"), 1)
    checks.equals("delete_200", deleted.status_code, 200)
    return ctx.result(checks, actual=f"create={created.status_code}, delete={deleted.status_code}")


@scenario(
    id="skills_endpoint_regression",
    name="Skill catalogue endpoint still works",
    category=Category.REGRESSION,
    description="The agent skills endpoint must list the six study skills plus the fallback.",
    expected="HTTP 200 and at least 7 skills",
)
async def skills_endpoint_regression(ctx):
    async with ctx.api_client() as client:
        response = await client.get("/api/v1/agent/skills")
    payload = response.json()
    checks = Checks()
    checks.equals("status_200", response.status_code, 200)
    checks.at_least("skill_count", len(payload) if isinstance(payload, list) else 0, 7)
    names = {item.get("name") for item in payload} if isinstance(payload, list) else set()
    checks.check(
        "study_skills_present",
        {"homework_helper", "ai_notes", "flashcards", "test_prep", "study_planner", "progress_analysis"}.issubset(names),
        f"names={sorted(names)}",
    )
    return ctx.result(checks, actual=f"skills={len(payload) if isinstance(payload, list) else 0}")
