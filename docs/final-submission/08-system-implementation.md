# 8. System Implementation

## 8.1 Overview

StudyX is a two-tier web application. The backend is an asynchronous FastAPI service
using SQLAlchemy 2.0, `aiosqlite` and Pydantic v2. The frontend is a React 18 and
TypeScript single-page application built with Vite. The AI agent runs inside the
backend and shares the service and repository layers used by the REST endpoints.

## 8.2 Backend Structure

```
backend/
├── app/
│   ├── main.py                  # lifespan, CORS, error handlers, routers
│   ├── core/ database/ models/  # settings, security, sessions, migrations, 16 ORM models
│   ├── schemas/ routers/        # Pydantic contracts; auth, documents, resources, agent, memory
│   ├── repositories/ services/  # data access and business logic
│   ├── agent/                   # orchestrator, classifier, prompts, skills, tools, memory, providers
│   ├── harness/                 # scenarios, evaluator, metrics, reports, runner
│   └── utils/                   # error types and pagination
├── tests/                       # pytest suites and live E2E scripts
├── data/ uploads/<user_id>/     # SQLite files and per-student uploads
├── reports/harness/             # preserved JSON and Markdown reports
└── requirements.txt
```

## 8.3 Frontend Structure

```
frontend/src/
├── components/                  # layout (Sidebar, Topbar, ProtectedRoute) and UI primitives
├── context/ hooks/ layouts/     # auth and toast state, useAsync, AppLayout
├── features/                    # agent, documents, flashcards, quizzes
├── pages/                       # routed pages, Login, NotFound, Harness
├── services/                    # api.ts plus one module per backend domain
├── test/ types/ utils/          # Vitest setup and tests, API contracts, helpers
├── App.tsx  main.tsx  styles/   # route table, React root, Tailwind entry
```

## 8.4 Request Lifecycle

1. The browser sends a request through Axios, which attaches the bearer token.
2. FastAPI applies CORS using the explicit `FRONTEND_ORIGINS` allow-list.
3. Routers resolve `get_db` (an `AsyncSession`) and `get_current_user` (JWT validation).
4. The service applies business rules and calls repositories.
5. Repositories issue SQLAlchemy queries scoped by `user_id`.
6. `get_db` commits on success and rolls back on an exception.
7. Pydantic response models serialise the result.
8. `AppError` becomes `{detail, error_code}`; unexpected exceptions become `500 INTERNAL_ERROR`.

The agent endpoint continues from the router into `AgentOrchestrator.handle()`, which
performs intent classification, memory retrieval, skill selection, tool execution,
response validation and execution logging.

## 8.5 Layering

| Layer | Responsibility | Examples |
|---|---|---|
| Routers | HTTP parsing, dependencies, status codes | `routers/documents.py` |
| Schemas | Request and response validation | `DocumentResponse` |
| Services | Business rules, ownership checks, orchestration | `DocumentService`, `MemoryService` |
| Repositories | Queries and persistence | `DocumentRepository`, `AgentLogRepository` |
| Models and agent | ORM tables; skills, tools, prompts, memory | `models/tables.py`, `agent/` |

Routers stay thin. Ownership checks appear at both the service and tool boundaries so
a missing filter cannot expose another student's data.

## 8.6 Authentication Flow

- Registration validates input, rejects duplicates, hashes with bcrypt cost 12, creates a user and profile, and returns a token.
- Login verifies the hash and issues an HS256 JWT containing `sub`, `iat` and `exp`, valid for 60 minutes.
- `get_current_user` requires a bearer token, rejects invalid or expired tokens with `401`, and loads the active user.
- The signing key comes from `SECRET_KEY`; no credential is hard-coded in source.

The frontend stores the JWT in `localStorage["studyx.auth.token"]`. The Axios request
interceptor attaches it, and the response interceptor clears it and emits an
unauthorised event on any `401`. `AuthProvider` then returns the user to `/login`, and
`ProtectedRoute` validates the session on boot through `GET /api/users/me`.

## 8.7 Document Upload and Download Pipeline

**Upload**

1. The client sends `multipart/form-data` to `POST /api/documents`.
2. The service validates the extension against `pdf`, `txt` and `md`.
3. The file is streamed in 1 MB blocks and rejected once it exceeds the 20 MB limit.
4. The stored name is a UUID plus the original extension and is written under
   `uploads/<user_id>/`.
5. A `study_documents` row stores the original name, stored path, size, MIME type and
   course tag.

Upload does not extract text. PDF pages and text paragraphs are extracted on demand by
the agent tools; `document_chunks` is used when rows exist, otherwise the search tool
derives page or paragraph units at query time. This limitation is documented openly.

**Download and delete**

- `GET /api/documents/{id}/file` loads the document with an owner check and returns a
  `FileResponse` with the original filename.
- `DELETE /api/documents/{id}` deletes the file first and then the database row. A
  missing file is tolerated so that a moved file cannot block row deletion.

## 8.8 Frontend Routing

| Path | Page | Access |
|---|---|---|
| `/login`, `/register` | Shared authentication page | Public |
| `/dashboard` | Dashboard | Authenticated |
| `/assistant`, `/homework`, `/notes` | Assistant, Homework, Notes | Authenticated |
| `/flashcards`, `/test-prep`, `/progress` | Flashcards, Test Preparation, Progress | Authenticated |
| `/planner`, `/documents` | Study Planner, My Documents | Authenticated |
| `/settings`, `/harness` | Settings and memory, Evaluation dashboard | Authenticated |
| `*` | Not Found | Authenticated |

## 8.9 Frontend Service Layer

All services import one Axios instance from `services/api.ts`, with `VITE_API_BASE_URL`
defaulting to `http://localhost:8000`. Modules include `auth.service`, `agent.service`,
`documents.service`, `notes.service`, `flashcards.service`, `quizzes.service`,
`planner.service`, `progress.service`, `memory.service` and `harness.service`.

Content generation uses `POST /api/v1/agent/chat`; lists, edits, downloads, reviews and
attempts use conventional REST endpoints. The older `/generate` endpoints remain
deterministic stubs and are not used for generation. Agent metadata such as intent,
skill, provider, tools and warnings is displayed under each answer.

## 8.10 Running the Applications

Backend:

```powershell
cd backend
copy .env.example .env
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Swagger UI is at `http://localhost:8000/docs`, health at `/api/health`, and the frontend
origin must appear in `FRONTEND_ORIGINS`.

Frontend:

```powershell
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

The development server runs at `http://localhost:5173`. Verification commands are
`npm test` and `npm run build`; backend verification is `python -m pytest -q`.

## 8.11 Implementation Notes

- The backend suite finished with 206 passing tests; the frontend with 39 passing tests.
- The live HTTP integration scripts passed 40 of 40 and 24 of 24 checks.
- Scanned PDFs are detected and reported; OCR is not implemented.
- Conversation turns are not persisted between chat requests.
- Development mode enables SQL echo through the SQLAlchemy engine configuration.
