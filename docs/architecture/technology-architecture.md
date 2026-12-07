# Technology Architecture

## 1. Why This Stack

The stack was chosen with three priorities:

1. **Univerity-project feasibility** — everything must install with `npm install` + `pip install` and run on a single laptop in under 5 minutes. No Docker, no Kubernetes, no managed cloud services.
2. **Pydantic everywhere** — FastAPI, SQLAlchemy 2.0 typed queries, and agent I/O all flow through Pydantic models. This reduces bugs and makes the contract between layers explicit.
3. **LLM provider agnosticism** — the `LLMProvider` abstract class means we can demo with mock, test with a local Ollama instance, or point to OpenAI's API without changing any agent code.

### Technology justification

| Choice | Why | Alternative rejected |
|--------|-----|----------------------|
| React 18 + TypeScript | Type safety on the frontend; massive ecosystem; Vite makes iteration fast | Next.js — overkill for an SPA; Solid — smaller ecosystem for students |
| Vite | Faster cold start than CRA/webpack; modern ES module dev experience | CRA — deprecated; webpack — too slow |
| Tailwind CSS | Utility-first, no naming debates, consistent design system via `tailwind.config.js` | CSS Modules — naming overhead; styled-components — runtime cost |
| Lucide React | Consistent icon set, tree-shakeable, zero runtime | Material UI icons — larger; custom SVG — maintenance |
| Recharts | React-native, composable, easy to wire to API data | Chart.js — less React-native; D3 — too low-level |
| FastAPI | Async, auto-OpenAPI docs, Pydantic-first, performance on par with Node | Flask — no Pydantic, manual OpenAPI; Django — too heavy |
| SQLAlchemy 2.0 | Async engine, typed queries, migrations via Alembic | Raw sqlite3 — no ORM; Tortoise ORM — smaller community |
| SQLite | Zero-config file-based DB; perfect for single-user demo | PostgreSQL — requires installation; MySQL — same |
| Pydantic | Already used by FastAPI; reuse for agent I/O schemas | Marshmallow — less integrated; dataclasses — no validation |

---

## 2. Frontend Architecture

### Folder layout (planned)

```
frontend/
├── public/
├── src/
│   ├── api/              # Axios instance + per-endpoint functions
│   │   ├── client.ts
│   │   ├── documents.ts
│   │   ├── homework.ts
│   │   ├── notes.ts
│   │   ├── flashcards.ts
│   │   ├── quizzes.ts
│   │   ├── planner.ts
│   │   └── progress.ts
│   ├── components/       # Reusable UI components
│   │   ├── layout/       # Sidebar, Header, PageWrapper
│   │   ├── ui/           # Button, Input, Card, Spinner, DisclaimerBanner
│   │   ├── charts/       # Recharts wrapper components
│   │   └── flashcards/   # CardFlip, StudyControls
│   ├── pages/            # One folder per route
│   │   ├── Dashboard/
│   │   ├── Documents/
│   │   ├── Homework/
│   │   ├── Notes/
│   │   ├── Flashcards/
│   │   ├── Quizzes/
│   │   ├── Planner/
│   │   ├── Progress/
│   │   └── Tutor/
│   ├── hooks/            # Custom hooks (useAgent, useDocuments, etc.)
│   ├── types/            # Shared TypeScript types mirroring backend Pydantic schemas
│   ├── context/          # React Context (user settings, agent disclaimer, etc.)
│   ├── App.tsx
│   ├── main.tsx
│   └── index.css         # Tailwind directives
├── index.html
├── vite.config.ts
├── tailwind.config.js
├── tsconfig.json
└── package.json
```

### State management strategy

- **Server state** (documents, notes, flashcards, quiz results) → fetched from API, stored in component-local `useState`, passed down via props.
- **Global UI state** (sidebar collapsed, disclaimer visibility, current course filter) → React Context.
- **No Redux/Zustand** — the data surface for a single-user study app is small enough that global stores add complexity without benefit.

---

## 3. Backend Architecture

### Folder layout (planned)

```
backend/
├── app/
│   ├── main.py                    # FastAPI app, CORS, startup hooks
│   ├── config.py                  # Settings from .env via Pydantic Settings
│   ├── database.py                # SQLAlchemy engine + SessionLocal + Base
│   ├── models/                    # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── document.py
│   │   ├── homework.py
│   │   ├── notes.py
│   │   ├── flashcard.py
│   │   ├── quiz.py
│   │   ├── planner.py
│   │   └── agent.py
│   ├── schemas/                   # Pydantic request/response schemas
│   │   ├── user.py
│   │   ├── document.py
│   │   ├── homework.py
│   │   ├── notes.py
│   │   ├── flashcard.py
│   │   ├── quiz.py
│   │   ├── planner.py
│   │   ├── agent.py
│   │   └── common.py              # Error envelope, pagination
│   ├── api/                       # FastAPI routers (one per endpoint group)
│   │   ├── deps.py                # Dependency injection helpers (get_db, get_agent)
│   │   └── routes/
│   │       ├── users.py
│   │       ├── documents.py
│   │       ├── homework.py
│   │       ├── notes.py
│   │       ├── flashcards.py
│   │       ├── quizzes.py
│   │       ├── planner.py
│   │       ├── progress.py
│   │       ├── agent.py
│   │       └── logs.py
│   ├── services/                  # Business Logic Layer
│   │   ├── document_service.py
│   │   ├── homework_service.py
│   │   ├── notes_service.py
│   │   ├── flashcard_service.py
│   │   ├── quiz_service.py
│   │   ├── planner_service.py
│   │   └── progress_service.py
│   ├── agent/                     # AI Agent Layer
│   │   ├── __init__.py
│   │   ├── orchestrator.py
│   │   ├── skill_registry.py
│   │   ├── tool_registry.py
│   │   ├── memory_manager.py
│   │   ├── prompt_manager.py
│   │   ├── llm/
│   │   │   ├── __init__.py
│   │   │   ├── base.py            # LLMProvider abstract class
│   │   │   ├── mock.py
│   │   │   └── openai_compatible.py
│   │   ├── skills/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── homework_helper.py
│   │   │   ├── ai_notes.py
│   │   │   ├── flashcards.py
│   │   │   ├── test_prep.py
│   │   │   ├── study_planner.py
│   │   │   └── tutor.py
│   │   └── tools/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── pdf_parser.py
│   │       ├── text_chunker.py
│   │       ├── semantic_retriever.py
│   │       ├── srs_calculator.py
│   │       ├── quiz_grader.py
│   │       ├── mastery_calculator.py
│   │       ├── scheduler.py
│   │       └── disclaimer.py
│   └── prompts/                   # Prompt template files (loaded by Prompt Manager)
│       ├── homework_helper.txt
│       ├── ai_notes.txt
│       ├── flashcards.txt
│       ├── test_prep.txt
│       ├── study_planner.txt
│       └── tutor.txt
├── data/                          # SQLite file (gitignored)
├── tests/
├── alembic/                       # DB migrations (optional, can use create_all)
├── requirements.txt
└── .env.example
```

### Dependency injection

FastAPI's `Depends` mechanism is used to provide:

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def get_agent():
    # initialized once at startup via lifespan
    return app.state.agent_orchestrator

@router.post("/homework", response_model=HomeworkResponse)
async def create_homework(
    body: HomeworkRequest,
    db: AsyncSession = Depends(get_db),
    agent: AgentOrchestrator = Depends(get_agent),
):
    return await HomeworkService(db, agent).handle(body)
```

---

## 4. Build and Run

### Development

```bash
# Terminal 1 — backend
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm install
npm run dev          # Vite on port 5173, proxies /api → :8000
```

### Production build (for demo recording)

```bash
cd frontend && npm run build    # emits frontend/dist/
# FastAPI serves static files from frontend/dist/ via StaticFiles mount
# One server, one port — no reverse proxy needed
```

---

## 5. Package version pinning (initial plan)

| Package | Version | Notes |
|---------|---------|-------|
| Python | 3.11 | asyncio stable; FastAPI 0.110+ requires ≥3.8 |
| FastAPI | 0.115 | latest stable as of 2025 |
| Uvicorn | 0.32 | ASGI server |
| SQLAlchemy | 2.0.36 | typed async engine |
| aiosqlite | 0.20 | async SQLite driver |
| Pydantic | 2.9 | Settings v2 included |
| pypdf or pdfminer.six | latest | PDF text extraction |
| alembic | 1.13 | migrations (optional for single-user SQLite) |
| React | 18.3 | current stable |
| Vite | 5.x | stable |
| Tailwind | 3.x | stable |
| Lucide React | 0.400+ | latest |
| Recharts | 2.12+ | latest |

---

## 6. Security boundary

Even though this is a single-user local app, these design points prevent accidental data leakage:

- **Filesystem sandbox.** Uploaded documents go into `backend/data/uploads/{user_id}/` — never into a shared temp dir that another process could read.
- **No string interpolation into SQL.** All DB queries use SQLAlchemy ORM — no raw f-string SQL.
- **Path traversal protection.** Document file paths are constructed with `Path` objects and validated to stay within the upload directory.
- **Secrets isolation.** `.env` is gitignored. The API key is only ever read into an in-memory string — never written to DB, logs, or API responses.
