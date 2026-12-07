# Backend Detailed Design

## Overview

The StudyX backend is an async FastAPI application built on Python 3.13, SQLAlchemy 2.0 (typed async), SQLite (aiosqlite), and Pydantic v2. This document details the implementation that followed Step 2's architecture — it does not replace [docs/architecture/system-architecture.md](../architecture/system-architecture.md).

## Implemented Modules

```
backend/
├── app/
│   ├── main.py                         # FastAPI app, lifespan, global handlers, router registration
│   ├── core/
│   │   ├── config.py                   # Pydantic Settings from .env
│   │   └── security.py                 # bcrypt hash/verify + python-jose JWT
│   ├── database/
│   │   ├── base.py                     # DeclarativeBase + Timestamp mixins
│   │   └── connection.py               # Async engine, session factory, init_db()
│   ├── models/tables.py                # All 16 SQLAlchemy ORM models
│   ├── schemas/
│   │   ├── common.py                   # Error envelope, PaginatedResponse, Token, Health
│   │   └── resource.py                 # Auth/user/doc/note/flashcard/quiz/planner/progress/agent schemas
│   ├── routers/
│   │   ├── deps.py                     # get_db + get_current_user dependency
│   │   ├── auth.py                     # /api/auth/* + /api/users/*
│   │   ├── documents.py                # /api/documents/*
│   │   └── resources.py                # homework, notes, flashcards, quizzes, planner, progress, agent, logs
│   ├── repositories/
│   │   ├── user_repository.py          # User + UserProfile CRUD
│   │   ├── document_repository.py      # StudyDocument + DocumentChunk CRUD
│   │   └── resource_repositories.py    # Notes, Flashcards, Quizzes, Planner, Progress, Homework, AgentLogs
│   ├── services/
│   │   ├── auth_service.py             # register + login + profile update
│   │   ├── document_service.py         # upload validation + file save + metadata persistence
│   │   └── resource_services.py        # notes, flashcards, quiz, planner, progress, homework, agent stubs
│   └── utils/
│       ├── errors.py                   # AppError + factory helpers (not_found, conflict, forbidden, unauthorized...)
│       └── pagination.py               # compute_pagination + paginate
├── tests/
│   ├── conftest.py                     # test engine (in-memory SQLite), client, auth_headers fixtures
│   ├── test_health.py                  # app startup, root, /api/health, OpenAPI/Swagger
│   ├── test_auth.py                    # register, login, validation, protected routes, token
│   ├── test_documents.py              # upload types, size, ownership isolation, delete
│   └── test_crud.py                    # notes, flashcards, review, quiz+attempt, planner, progress, agent, data isolation
├── data/studyx.db                      # SQLite file (created at startup if missing)
├── uploads/                             # uploaded files grouped by user_id
├── requirements.txt
├── .env.example
├── pytest.ini
└── README.md
```

## Auth and Security Implementation

### Passwords

`bcrypt==4.2.0` is used directly (no `passlib` wrapper) to avoid the binary-compatibility issues reported on some Windows + recent-bcrypt setups. `bcrypt.gensalt(rounds=12)` and `bcrypt.checkpw()` are the only two operations.

### JWT

`python-jose==3.3.0` + `cryptography` provide signed JWTs. Claims: `sub` (user id as string), `email` (for debugging), `iat`, `exp`. HS256 with a 64-char random `SECRET_KEY` from `.env`.

### Current-user dependency

`get_current_user` extracts the Bearer token, decodes it, looks up the user by id. Returns 401 with `WWW-Authenticate: Bearer` header on any failure. All resource routers require this dependency.

### Input validation

- **Pydantic v2** — every request body is typed and validated; FastAPI auto-rejects with 422 on bad payloads.
- **File upload** — server-side validation of file extension (only `pdf`, `txt`, `md`), MIME type, and byte size against `MAX_UPLOAD_SIZE_MB`.
- **No raw SQL** — all DB access goes through SQLAlchemy ORM.

### User data isolation

Every repository filter includes `user_id`. Services check that the resource being accessed belongs to `current_user.id` — if not, a 403 `forbidden` error is raised.

## Database Implementation Notes

### Session lifecycle

FastAPI's `get_db` dependency yields an `AsyncSession`, commits on success, rolls back on exception. Test fixtures override this with an in-memory SQLite engine.

### Schema creation

`init_db()` runs `Base.metadata.create_all()` against the configured engine at every startup — idempotent. Alembic migrations are not yet wired in; `create_all` is sufficient for Step 3.

### 16 tables

All tables from [database-design.md](../architecture/database-design.md) were implemented. Table names match exactly. Every child table carries `user_id` as both a foreign key and an index.

### Key model details

| Model | Notes |
|-------|-------|
| `User` | Single email unique constraint, `display_name` default "Student", timestamps |
| `UserProfile` | 1:1 with User, `daily_study_hours` + `academic_level` |
| `StudyDocument` | `course_tag` indexed; `topic_tags` is comma-separated string (denormalized by design) |
| `DocumentChunk` | FK cascade delete with document |
| `Flashcard` | `box` 1–5, `next_review_date` indexed for "due today" queries |
| `Quiz` / `QuizQuestion` / `QuizAttempt` | `QuizQuestion.options` and `source_document_ids` stored as JSON text |
| `LearningProgress` | Unique `(user_id, topic)`, CHECK constraint on `mastery_score` 0–100 |
| `AgentExecutionLog` | Append-only; prompt truncated at 4000 chars before storage |

## Services — AI Stubs

Per project rules, the real AI Orchestrator is **not yet implemented**. Instead, the following services return deterministic, structured responses so the API contract is demonstrable:

| Service | Behavior |
|---------|----------|
| `NotesService.generate` | Returns N stub sections with style-appropriate title |
| `FlashcardService.generate` | Creates N flashcards, mixing QA/cloze types, initial box=1 |
| `QuizService.generate` | Creates MCQ (correct index known) or TF questions |
| `QuizService.take_attempt` | Auto-grades, computes per-question results, updates `learning_progress` |
| `AgentService.invoke` | Writes to `agent_execution_logs`, returns stub response |
| `AgentService.tutor` | Writes to `agent_execution_logs`, returns greeting + follow-up question |

These will be swapped in Step 4 by replacing the call internals (the `generate`, `take_attempt`, `invoke` methods) with calls to the real Agent Orchestrator. The router and schema boundaries remain stable.

## Global Error Handling

A single `AppError(HTTPException)` subclass carries both a `status_code` and an optional `error_code`. All services raise `AppError`; FastAPI's exception handler translates it into the consistent envelope `{detail, error_code}`. A fallback handler catches unhandled exceptions and returns 500.

## Running the Backend

```bash
cd backend

# Copy env template
copy .env.example .env
# Edit .env — at minimum set SECRET_KEY to a long random string

# Install dependencies (one-time)
pip install -r requirements.txt

# Run in dev mode (auto-reload)
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or run without reload
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Endpoints:
- Root: `GET /`
- Health: `GET /api/health`
- OpenAPI JSON: `GET /openapi.json`
- Swagger UI: `GET /docs`
- ReDoc: `GET /redoc`

## Known Limitations (documented assumptions)

| # | Item | Plan |
|---|------|------|
| L1 | No PDF text extraction — document upload stores metadata only | Step 4 will add `pypdf`/`pdfminer.six` + `DocumentChunk` population |
| L2 | Notes, flashcards, quiz generation are deterministic stubs | Step 4 swaps internals to call Agent Orchestrator |
| L3 | Semantic retrieval not implemented | Step 4 will add keyword+tag match in Memory Manager |
| L4 | Auth is single-user (no multi-tenant admin) | Out of scope for this project |
| L5 | Alembic migrations not wired in | `create_all` covers Step 3; migrations optional later |
| L6 | python-jose emits `utcnow()` deprecation warning | Library upstream; harmless, will be fixed in jose 3.4 |
