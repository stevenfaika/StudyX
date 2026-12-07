# StudyX – AI-Powered Study Partner

A university final-course project that leverages AI agents to assist students with homework, notes, flashcards, test preparation, and personalized learning.

## Project Introduction

University students face multiple pain points in their learning journey:
- Stuck on homework problems with no one to explain the solution step-by-step
- Spending hours manually summarizing textbooks and lecture slides
- Forgetting key concepts because they lack an efficient review system
- Feeling overwhelmed before exams due to poor planning and lack of targeted practice
- Having no clear visibility into which topics they have mastered vs. which need more attention

**StudyX** addresses these problems by acting as an intelligent study partner powered by a configurable multi-agent architecture. Students upload documents, ask questions, and interact with specialized AI skills that adapt to their learning style and progress.

## Project Objectives

1. **Improve learning outcomes** by providing instant, contextual AI assistance for homework and study material comprehension.
2. **Automate repetitive study tasks** such as note generation, flashcard creation, and practice quiz generation.
3. **Personalize the learning experience** using a memory manager that tracks student progress, weak areas, and study history.
4. **Deliver a flexible AI agent framework** with a pluggable skill registry, tool registry, and LLM provider interface — making the system extensible for future skills and model swaps.
5. **Serve as a complete software engineering showcase** demonstrating full-stack development, system design, AI agent engineering, and software testing methodology.

## Main Features (by module)

| # | Module | Description | Status |
|---|--------|-------------|--------|
| 1 | **AI Homework Helper** | Submit a problem and receive a step-by-step explanation with a final answer; sessions are saved. | Implemented |
| 2 | **AI Notes Generator** | Paste lecture material (or reference an uploaded PDF/TXT/MD) and generate structured study notes; save, reopen, and edit them. | Implemented |
| 3 | **Flashcard Generator** | Create flashcard sets with spaced-repetition boxes, flip and review cards, and track the next review. | Implemented |
| 4 | **Test Preparation** | Generate practice quizzes from material, answer multiple-choice/true-false questions, receive an auto-graded score and explanations, and review attempt history. | Implemented |
| 5 | **AI Tutor** | Open-ended questions are answered through the shared general-question skill; tutoring is not a separately calibrated adaptive tutor. | Implemented (general fallback) |
| 6 | **Personalized Study Planner** | Create a plan from a goal and exam date, with daily tasks that can be completed or deleted. | Implemented |
| 7 | **Progress Analysis** | View average quiz score, study activity, topic mastery, and strong/weak topics from real attempts and tasks. | Implemented |
| 8 | **Document Management** | Upload PDF/TXT/MD files up to 20 MB, search metadata, download, and delete; extracted text feeds the document tools. | Implemented |

## High-Level Architecture

StudyX is a **six-layer monolithic web application** with a pluggable AI agent subsystem:

```
┌──────────────────────────────────────────────────┐
│  Frontend Layer (React + TypeScript + Tailwind)   │
└────────────────────┬─────────────────────────────┘
                     │ HTTP/JSON
┌────────────────────▼─────────────────────────────┐
│  API Layer (FastAPI · Pydantic)                  │
└────────────────────┬─────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────┐
│  Business Logic Layer (Python services)          │
└────────┬─────────────────────┬───────────────────┘
         │                     │
┌────────▼────────┐   ┌────────▼────────────────────┐
│  AI Agent Layer  │   │  Data Layer (SQLAlchemy +   │
│  Orchestrator    │   │  SQLite · 16 tables)        │
│  Skill/Tool Reg. │   └─────────────────────────────┘
│  Memory Mgr.     │
│  Prompt Mgr.     │
└────────┬────────┘
         │
┌────────▼──────────────────────────────────────────┐
│  LLM Provider Interface (mock · OpenAI-compatible) │
└──────────────────────────────────────────────────┘
```

**Architecture highlights:**
- Agent Orchestrator runs a **9-step request-response pipeline** per user intent (validation → intent classify → skill select → memory retrieve → prompt compose → skill execute → validate → respond → log).
- **6 custom AI skills** (HomeworkHelperSkill, AINotesSkill, FlashcardSkill, TestPrepSkill, StudyPlannerSkill, ProgressAnalysisSkill), plus a GeneralQuestionSkill fallback for tutor, document and general questions, with decorator-based open/closed registration.
- **9 callable tools** (PDF reader, document search, calculator, web search, flashcards, quiz generator, study planner, progress database, file manager) each with Pydantic input schemas, per-tool timeouts, and user-scoped data access.
- **16 SQLite tables** fully normalized with `user_id` foreign keys for single-user isolation.
- **Env-switchable LLM provider** — one `.env` variable swap between mock (deterministic) and OpenAI-compatible (real API).

Detailed architecture docs:
- [system-architecture.md](docs/architecture/system-architecture.md) — six-layer stack, cross-cutting concerns
- [agent-architecture.md](docs/architecture/agent-architecture.md) — 9-step pipeline, 6 skills, 9 tools, interfaces
- [technology-architecture.md](docs/architecture/technology-architecture.md) — folder layouts, dependency injection, build
- [system-workflow.md](docs/architecture/system-workflow.md) — 7 Mermaid diagrams (overall flow, agent pipeline, document upload, flashcards, quiz+progress, planner, tutor chat)
- [database-design.md](docs/architecture/database-design.md) — 16 tables with columns, types, FKs, constraints
- [er-diagram.mmd](docs/architecture/er-diagram.mmd) — Mermaid ER diagram
- [api-architecture.md](docs/architecture/api-architecture.md) — 11 endpoint groups, ~40 endpoints, error codes

## Technology Stack

### Frontend
- **React 18** — Component-based UI framework
- **TypeScript** — Static typing for maintainability
- **Vite** — Fast development build tool
- **Tailwind CSS** — Utility-first styling
- **React Router** — Client-side routing and protected layouts
- **Lucide React** — Consistent icon set
- **Recharts** — Data visualization for progress analytics
- **Axios** — Typed HTTP client with auth interceptors
- **React Hook Form** — Login, profile and generation forms
- **Vitest + React Testing Library** — Frontend component/integration tests

### Backend
- **Python 3.11+** — Primary language for AI orchestration and API
- **FastAPI** — High-performance asynchronous web framework
- **SQLAlchemy 2.0** — ORM for database access (typed async)
- **aiosqlite** — Async SQLite driver
- **SQLite** — Lightweight file-based database (suitable for single-user / demo deployment)
- **Pydantic v2** — Data validation and request/response schemas

### AI Agent Layer
- Custom agent framework built on top of an LLM abstraction
- Skills and tools registered via decorators or explicit registration
- In-memory + persistent memory via SQLAlchemy models
- Prompt templates managed as versioned strings with parameter substitution
- File-based prompt templates in `app/prompts/*.txt`

## Project Structure

```
StudyX/
├── backend/
│   ├── app/
│   │   ├── core/            # configuration, JWT security
│   │   ├── database/        # engine, session, migrations
│   │   ├── models/          # 16 SQLAlchemy tables
│   │   ├── schemas/         # Pydantic request/response contracts
│   │   ├── routers/         # auth, documents, resources, agent, memory, harness
│   │   ├── services/        # business rules and ownership checks
│   │   ├── repositories/    # aggregations and complex queries
│   │   ├── agent/           # orchestrator, skills, tools, prompts, memory
│   │   ├── harness/         # scenario registry, evaluator, metrics, reports
│   │   └── prompts/         # versioned prompt templates
│   ├── tests/               # pytest suites + live E2E scripts
│   ├── reports/harness/     # timestamped JSON/Markdown evaluation reports
│   ├── data/                # local SQLite databases (not committed)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # layout, UI primitives, charts
│   │   ├── pages/           # dashboard, assistant, study modules, harness
│   │   ├── services/        # typed Axios API clients
│   │   ├── context/         # authentication state
│   │   └── test/            # Vitest + React Testing Library suites
│   └── package.json
├── docs/
│   ├── requirements/        # Step 1 analysis
│   ├── architecture/        # system, agent, database, API diagrams
│   ├── detailed-design/     # module-level designs
│   ├── testing/             # test cases, results, security/performance reports
│   ├── final-submission/    # Step 12 report, manual, slides, scripts
│   └── ai-prompts/          # development log
└── README.md
```

## Environment Configuration

**Backend** — copy `backend/.env.example` to `backend/.env` and set:

| Variable | Purpose | Default / note |
|---|---|---|
| `SECRET_KEY` | JWT signing key | **Must be replaced** with a long random string |
| `DATABASE_URL` | SQLite connection | `sqlite+aiosqlite:///./data/studyx.db` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `60` |
| `FRONTEND_ORIGINS` | Allowed CORS origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `MAX_UPLOAD_SIZE_MB` | Upload limit | `20` |
| `ALLOWED_UPLOAD_EXTENSIONS` | Accepted types | `pdf,txt,md` |
| `LLM_PROVIDER` | Provider mode | `mock` or `openai_compatible` |
| `LLM_API_KEY` / `LLM_API_BASE` / `LLM_MODEL` | Real provider settings | Empty by default; never commit a key |
| `WEB_SEARCH_PROVIDER` | Search provider | `none` (reports unavailable) or `tavily` |
| `WEB_SEARCH_API_KEY` | Search key | Empty when no provider |
| `HARNESS_ENABLED` | Enable the harness | `true` |
| `HARNESS_ADMIN_EMAILS` | Harness execution allow-list | Empty → earliest registered account only |
| `HARNESS_REPORT_DIR` | Report directory | `backend/reports/harness` |
| `HARNESS_SCENARIO_TIMEOUT` | Per-scenario timeout | `120` seconds |

The harness settings are read directly from the environment (they are not in
`.env.example`); export them before starting the backend if you need to change
the defaults.

**Frontend** — copy `frontend/.env.example` to `frontend/.env.local`:

```
VITE_API_BASE_URL=http://localhost:8000
```

Never commit real API keys, tokens, or `.env` files.

## Documentation Structure

```
docs/
├── requirements/
│   ├── requirement-analysis.md      ✅ Step 1
│   ├── functional-requirements.md   ✅ Step 1
│   ├── non-functional-requirements.md ✅ Step 1
│   ├── user-stories.md              ✅ Step 1
│   └── acceptance-criteria.md       ✅ Step 1
├── architecture/
│   ├── system-architecture.md        ✅ Step 2
│   ├── agent-architecture.md        ✅ Step 2
│   ├── technology-architecture.md   ✅ Step 2
│   ├── system-workflow.md           ✅ Step 2
│   ├── database-design.md           ✅ Step 2
│   ├── er-diagram.mmd               ✅ Step 2
│   └── api-architecture.md          ✅ Step 2
├── detailed-design/
│   ├── backend-design.md              ✅ Step 3
│   ├── agent-orchestrator-design.md   ✅ Step 4
│   ├── agent-execution-flow.md        ✅ Step 4
│   ├── custom-skills-design.md        ✅ Step 5
│   ├── skill-workflows.md             ✅ Step 5
│   ├── agent-tools-design.md          ✅ Step 6
│   ├── tool-integration.md            ✅ Step 6
│   ├── frontend-design.md             ✅ Step 7
│   ├── ui-component-design.md         ✅ Step 7
│   ├── frontend-backend-integration.md ✅ Step 8
│   ├── memory-system-design.md        ✅ Step 9
│   ├── personalization-design.md      ✅ Step 9
│   ├── harness-engineering-design.md  ✅ Step 10
│   └── evaluation-metrics.md          ✅ Step 10
├── testing/
│   ├── backend-test-cases.md          ✅ Step 3
│   ├── backend-test-results.md        ✅ Step 3
│   ├── agent-test-cases.md            ✅ Step 4
│   ├── agent-test-results.md          ✅ Step 4
│   ├── custom-skills-test-cases.md    ✅ Step 5
│   ├── custom-skills-test-results.md  ✅ Step 5
│   ├── agent-tools-test-cases.md      ✅ Step 6
│   ├── agent-tools-test-results.md    ✅ Step 6
│   ├── frontend-test-cases.md         ✅ Step 7
│   ├── frontend-test-results.md       ✅ Step 7
│   ├── integration-test-cases.md      ✅ Step 8
│   ├── integration-test-results.md    ✅ Step 8
│   ├── memory-test-cases.md           ✅ Step 9
│   ├── memory-test-results.md         ✅ Step 9
│   ├── harness-test-cases.md          ✅ Step 10
│   ├── harness-test-results.md        ✅ Step 10
│   ├── harness-user-guide.md          ✅ Step 10
│   ├── system-test-plan.md            ✅ Step 11
│   ├── system-test-cases.md           ✅ Step 11
│   ├── system-test-results.md         ✅ Step 11
│   ├── bug-fix-log.md                 ✅ Step 11
│   ├── security-test-report.md        ✅ Step 11
│   ├── performance-test-report.md     ✅ Step 11
│   └── final-quality-assurance-report.md ✅ Step 11
└── ai-prompts/
    └── development-log.md             ✅ Step 1 (updated Step 2–11)
```

## Backend Quick Start

```bash
cd backend
copy .env.example .env        # edit SECRET_KEY to a long random string
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
# Swagger UI: http://localhost:8000/docs
# OpenAPI JSON: http://localhost:8000/openapi.json
# Health: http://localhost:8000/api/health
```

### Current backend capabilities

- ✅ User registration + login (bcrypt + JWT)
- ✅ Protected routes with `get_current_user` dependency
- ✅ Document upload (pdf/txt/md, size validation, unique filenames, filesystem isolation by user_id)
- ✅ PDF text extraction page by page (PyMuPDF) with scanned-PDF detection
- ✅ Notes CRUD (generation is deterministic stub for now)
- ✅ Flashcard set + flashcards + spaced-repetition review flow
- ✅ Quiz generation + MCQ/TF auto-grading + progress/mastery update
- ✅ Study planner with exam prioritization + daily task generation
- ✅ Progress dashboard aggregations (avg mastery, avg quiz score, trend)
- ✅ Global error handling → consistent `{detail, error_code}` envelope
- ✅ 16 SQLite tables fully created at startup

### AI Agent Layer (Step 4 — Implemented)

- ✅ `AgentOrchestrator` with the 9-step pipeline (validate → classify → select → memory → prompt → execute → validate → respond → log)
- ✅ Rule-based intent classifier for 9 intents (explicitly not an LLM)
- ✅ `SkillRegistry` with duplicate prevention and safe lookup (`BaseSkill` interface)
- ✅ `ToolRegistry` with input validation and error wrapping (`BaseTool` interface)
- ✅ `PromptManager` with intent-specific system prompts and fenced untrusted context
- ✅ `ResponseValidator` (empty/malformed/missing-source detection)
- ✅ `MockProvider` (deterministic, no network) and `OpenAICompatibleProvider` (httpx, timeout, no key leakage)
- ✅ Student-scoped `MemoryManager` over `agent_memories`
- ✅ Execution logging to `agent_execution_logs`
- ✅ `POST /api/v1/agent/chat` (JWT required) and `GET /api/v1/agent/skills`

Configure the provider in `backend/.env`:

```bash
LLM_PROVIDER=mock                 # default; deterministic, no network
# LLM_PROVIDER=openai_compatible  # requires the two values below
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=                      # never commit a real key
LLM_API_BASE=https://api.openai.com/v1
LLM_TIMEOUT_SECONDS=30
```

Try it:

```bash
curl -X POST http://localhost:8000/api/v1/agent/chat \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"message":"explain what an array is"}'
```

Registering a new skill: subclass `BaseSkill`, implement `execute()`, then add it
in `app/agent/skills/__init__.py::build_default_skill_registry()`. Registering a
tool: subclass `BaseTool` and call `ToolRegistry.register()` in
`build_default_orchestrator()`. No orchestrator changes needed.

### Six Study Skills (Step 5 — Implemented)

All six skills inherit `BaseSkill`, are registered in the existing
`SkillRegistry`, and share the Step 4 orchestrator, prompt manager, provider,
memory, and response validator.

| Skill | Intent | Persists to | Notes |
|---|---|---|---|
| `HomeworkHelperSkill` | `homework_help` | `homework_sessions` | Step-by-step coaching, hints-first mode, labels assumptions; refuses to fabricate a solution when only MockProvider is configured |
| `AINotesSkill` | `generate_notes` | `notes` | Notes from pasted text or a user-owned document (stored chunks, or text extracted on demand by the PDF reader); mock mode builds a source-quoting outline |
| `FlashcardSkill` | `generate_flashcards` | `flashcard_sets`, `flashcards` | Generate / list / review actions; difficulty + count; SRS fields |
| `TestPrepSkill` | `test_preparation` | `quizzes`, `quiz_questions`, `quiz_attempts`, `learning_progress` | MCQ + true/false + short answer, grading, scores, weak topics |
| `StudyPlannerSkill` | `create_study_plan` | `study_plans`, `study_tasks` | Deadline/daily-hours parsing, per-day budget enforcement, task completion |
| `ProgressAnalysisSkill` | `analyze_progress` | read-only | Metrics computed only from the authenticated student's rows; explicit "not enough data" path |

`general_question` (from Step 4) remains the fallback for `tutor_question` and
`document_question`.

Skill-specific parameters can be supplied through the optional `options` object:

```bash
curl -X POST http://localhost:8000/api/v1/agent/chat \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"message":"generate notes for this passage","options":{"source_text":"Photosynthesis is ..."}}'
```

Mock mode is explicit: every fallback response carries a "no real AI model was
used" banner and a warning, and mock output is never presented as AI-authored
academic advice.

### Nine Agent Tools (Step 6 — Implemented)

All nine tools live in `backend/app/agent/tools/`, inherit the Step 4
`BaseTool` contract, declare Pydantic input schemas, and are registered through
`build_default_tool_registry()`.

| Tool | Name | Purpose | Primary security control |
|---|---|---|---|
| `PDFReaderTool` | `pdf_reader` | Page-by-page PDF text extraction (PyMuPDF) | Ownership check + upload-dir path guard |
| `DocumentSearchTool` | `document_search` | Keyword search across the student's documents | Owner-scoped queries; foreign ids return nothing |
| `CalculatorTool` | `calculator` | Arithmetic, percentages, powers, safe functions | AST whitelist; no `eval`/code execution |
| `WebSearchTool` | `web_search` | Configurable external search (Tavily) | Reports unavailability instead of fabricating |
| `FlashcardTool` | `flashcard_tool` | Flashcard/set CRUD + spaced review | Every query scoped by `user_id` |
| `QuizGeneratorTool` | `quiz_generator` | MCQ/TF/short-answer generation and persistence | User-scoped; mock output labelled |
| `StudyPlanTool` | `study_plan_tool` | Day-by-day plans within a daily budget | User-scoped; no duplicate task generation |
| `ProgressDatabaseTool` | `progress_db` | Read-only real learning statistics | Read-only, user-scoped; no estimated numbers |
| `FileManagerTool` | `file_manager` | List/get/delete/validate study documents | Path-traversal + cross-user rejection |

Skill-to-tool wiring (tools are called only when needed):

| Skill | Tools |
|---|---|
| `HomeworkHelperSkill` | `calculator`, `document_search`, `web_search` |
| `AINotesSkill` | `pdf_reader`, `document_search` |
| `FlashcardSkill` | `pdf_reader`, `flashcard_tool` |
| `TestPrepSkill` | `pdf_reader`, `quiz_generator` |
| `StudyPlannerSkill` | `study_plan_tool` |
| `ProgressAnalysisSkill` | `progress_db` |
| Document workflows | `file_manager` |

Tool execution goes through `ToolRegistry`, which validates the payload,
enforces `timeout_seconds`, logs `tool=<name> status=… duration_ms=…`, and wraps
unexpected errors without leaking internal text. Retrieved PDF/web content is
treated as untrusted data inside fenced prompt context — never as system
instructions.

Web search is disabled by default:

```bash
WEB_SEARCH_PROVIDER=none          # default: honest "not configured" response
# WEB_SEARCH_PROVIDER=tavily
# WEB_SEARCH_API_KEY=            # never commit a real key
```

Design details: [agent-tools-design.md](docs/detailed-design/agent-tools-design.md)
and [tool-integration.md](docs/detailed-design/tool-integration.md).

### Frontend SPA (Step 7 — Implemented)

A complete React 18 + TypeScript + Vite client lives in [`frontend/`](frontend/).

- **11 authenticated pages**: Dashboard, AI Study Assistant, Homework Helper,
  AI Notes, Flashcards, Test Preparation, Study Planner, Progress Analysis,
  My Documents, Settings, plus Login/Register and a 404 page.
- **Layout**: collapsible desktop sidebar, mobile drawer, sticky topbar with
  document search, today's-task notifications, and a real profile menu.
- **Agent-first generation**: notes, flashcards, quizzes, homework help,
  study plans and progress recommendations call the real
  `POST /api/v1/agent/chat`. Lists, edits, downloads, reviews and attempts use
  the real REST endpoints. Deterministic Step-3 stub endpoints are intentionally
  not used for generation.
- **Honest UI**: no invented statistics, the mock provider is labelled, and
  backend gaps (planner task title editing, theme preference) are explained in
  the UI rather than faked.
- **Auth**: JWT in `localStorage`, Axios bearer interceptor, global 401 logout,
  403 message handling, protected routes.
- **Charts**: Recharts dashboards for weekly activity, quiz trend and topic
  mastery, built only from returned records.
- **Tests**: 39 Vitest/React Testing Library tests across 10 files.

```bash
cd frontend
copy .env.example .env.local     # VITE_API_BASE_URL=http://localhost:8000
npm install
npm run dev                      # http://localhost:5173
npm test                         # 10 files / 39 tests
npm run build                    # tsc --noEmit && vite build
```

The backend must list the frontend origin in `FRONTEND_ORIGINS` (see
`backend/.env.example`); otherwise the browser blocks requests at preflight.

Frontend documentation:
- [frontend-design.md](docs/detailed-design/frontend-design.md) — architecture, routing, services, endpoint map, page behaviour
- [ui-component-design.md](docs/detailed-design/ui-component-design.md) — design system, component inventory, states, accessibility, responsive rules
- [frontend-backend-integration.md](docs/detailed-design/frontend-backend-integration.md) — Step 8 configuration, CORS, auth flow, endpoint map, fixes, limitations
- [frontend-test-cases.md](docs/testing/frontend-test-cases.md) — component test cases
- [frontend-test-results.md](docs/testing/frontend-test-results.md) — component test run results
- [integration-test-cases.md](docs/testing/integration-test-cases.md) — Step 8 integration cases
- [integration-test-results.md](docs/testing/integration-test-results.md) — actual E2E results (40/40)

### Step 8 integration additions

The Step 8 pass made the SPA talk to the real service end-to-end:

- **CORS** is configuration-driven (`FRONTEND_ORIGINS`), explicit origins only.
- **Flashcard set listing bug fixed** — `GET /api/flashcards/sets` used to raise
  `MissingGreenlet` (500) when computing `card_count`; cards are now eager-loaded.
- **New endpoints**: `PATCH /api/flashcards/{id}`, `DELETE /api/flashcards/{id}`,
  `DELETE /api/planner/tasks/{id}`, and `q` keyword search on
  `GET /api/documents`.
- **Uploads** no longer set a manual `Content-Type`, so the multipart boundary
  is generated correctly.
- **Session handling** distinguishes a failed login from an expired token.
- **Harness**: `backend/tests/e2e_step8.py` runs the full student journey and
  negative cases against a live server (40 checks).

```bash
cd backend
python -m pytest tests -q          # 188 passed
python tests/e2e_step8.py          # 40 passed, 0 failed (needs running server)
```

### Step 9 memory and personalization

A dedicated subsystem at `backend/app/agent/memory/` turns saved student
context into personalized answers, plans and progress reports.

- **One store, extended** — the existing `agent_memories` table gains
  `memory_type`, `subject`, `source`, `enabled`, `last_used_at`; no duplicate
  memory table. `user_profiles.personalization_enabled` stores consent.
- **Five memory types** — profile, learning preference, academic context,
  interaction, and progress (derived from real mastery rows at request time).
- **Relevance retrieval** — keyword overlap × type weight + subject match +
  importance. Learning preferences always apply (max 2); unrelated notes do
  not. `policies.relevance_score` is the swap point for embeddings later.
- **Consent** — personalization defaults on; when off, retrieval returns
  nothing immediately and the API reports `personalization_enabled: false`.
- **Safety** — user-scoped queries with 404 on foreign ids, duplicate
  detection, 2,000-char cap, 200-row cap with eviction, rejection of
  secret-shaped and instruction-override content, and memory fenced as
  untrusted CONTEXT in prompts.
- **No auto-save of conversations** — only student-authored memories and
  derived progress snapshots are stored.
- **Planner** uses profile daily hours, memory subjects and weak topics from
  real records. **Progress analysis** adds saved preferences and keeps its
  "not enough data yet" rule.
- **Frontend** — Settings → Personalization & Memory: switch, list, add, edit,
  delete, clear-all (confirmed). Chat answers show `Memory: N used`.

```bash
cd backend
python -m pytest tests/test_memory.py -q   # 12 passed
python tests/e2e_memory.py                 # 24 passed, 0 failed (needs running server)
```

Docs: [memory-system-design.md](docs/detailed-design/memory-system-design.md),
[personalization-design.md](docs/detailed-design/personalization-design.md),
[memory-test-cases.md](docs/testing/memory-test-cases.md),
[memory-test-results.md](docs/testing/memory-test-results.md).

### Step 10 harness engineering

A real automated evaluation system at `backend/app/harness/` executes the
actual orchestrator, six skills, nine tools, memory services, authentication
and API routes.

- **Isolated by construction** — every run creates a temporary SQLite database,
  creates synthetic students, and disposes everything afterwards. Student data
  is never read or modified.
- **60 scenarios** across seven categories: routing (10), skills (8), tools
  (11), memory (7), security (12), output (6), regression (6).
- **Deterministic** — `MockProvider` by default; a configured real provider can
  be used, and the report always records the provider mode.
- **Honest reporting** — `skipped` is never counted as passed. Unconfigured web
  search is skipped with an explanation; no fabricated results are written.
- **Reports** — unique JSON + Markdown files in `backend/reports/harness/`
  with metrics, category summaries, scenario results, failures and skips.
- **Metrics** — pass rate uses executed scenarios only, and unavailable
  denominators report `null`/`unavailable`.
- **Authenticated API** — `POST /api/v1/harness/run` (administrator only),
  `GET /api/v1/harness/runs`, `/runs/{id}`, `/runs/{id}/report`. Execution runs
  in a background task.
- **Safe access control** — `HARNESS_ADMIN_EMAILS` allow-list; when
  empty, only the earliest registered account is the bootstrap administrator.
  Registration never grants admin access to everyone.
- **Frontend dashboard** — `/harness` shows the latest run, metrics, category
  results, scenario details, failures and recent reports, with real API data
  and loading/empty/error states.

```bash
cd backend
python -m app.harness.runner --suite all
python -m app.harness.runner --category security
python -m app.harness.runner --scenario calculator_safe_expression
```

Actual final run (2026-12-06):

```
Total: 60  Passed: 59  Failed: 0  Skipped: 1
Pass rate (passed / executed): 100.00%
Intent routing accuracy: 100.00%
Skill / tool / memory / output / security rates: 100.00%
```

The one skip is `web_search_reports_unavailable` because no search provider is
configured. Docs: [harness-engineering-design.md](docs/detailed-design/harness-engineering-design.md),
[evaluation-metrics.md](docs/detailed-design/evaluation-metrics.md),
[harness-test-cases.md](docs/testing/harness-test-cases.md),
[harness-test-results.md](docs/testing/harness-test-results.md),
[harness-user-guide.md](docs/testing/harness-user-guide.md).

### Step 11 system QA (complete)

Step 11 executed the full system test plan: backend, frontend, agent, database,
security, harness, end-to-end workflows A–I, performance, and accessibility.

- **Backend**: `python -m pytest -q` → **206 passed** (one new regression test).
- **Live HTTP E2E**: `tests/e2e_step8.py` → **40/40**;
  `tests/e2e_memory.py` → **24/24**; Step 11 probe → **31/31**.
- **Harness**: 60 scenarios → 59 passed, 0 failed, 1 skipped (web search not
  configured); 100% pass rate over executed scenarios.
- **Frontend**: 10 files / 39 tests passed; `tsc --noEmit && vite build`
  succeeded (845.54 kB JS / 243.78 kB gzip).
- **Live browser**: registration → dashboard, a real harness routing run
  (10/10), and all 9 main pages rendered without errors.
- **Database**: 16 tables, `PRAGMA foreign_key_check` clean, no orphan rows.
- **Fixed defect**: a tool error handler replaced an actionable
  `SkillUnavailableError` message with the class name; fixed with a regression
  test (see [bug-fix-log.md](docs/testing/bug-fix-log.md)).

Full details: [system-test-plan.md](docs/testing/system-test-plan.md),
[system-test-cases.md](docs/testing/system-test-cases.md),
[system-test-results.md](docs/testing/system-test-results.md),
[security-test-report.md](docs/testing/security-test-report.md),
[performance-test-report.md](docs/testing/performance-test-report.md),
[final-quality-assurance-report.md](docs/testing/final-quality-assurance-report.md).

### Not yet implemented

- ❌ OCR for scanned/image-only PDFs (detected and reported)
- ❌ Semantic/embedding document search (keyword only; result shape is future-ready)
- ❌ Embedding-based memory retrieval (lexical overlap only)
- ❌ Conversation persistence between chat turns
- ❌ Editing or deleting individual study tasks — **delete is now supported**; title/duration editing is not
- ❌ Full-text document search endpoint — keyword search over filename/course tag/topic tags is now server-side; file *content* search is not
- ❌ Dark theme / persisted theme preference
- ❌ Frontend code-splitting (single 845 kB bundle incl. Recharts)
- ❌ Human or LLM-judge evaluation of factual answer quality (the harness checks structure, routing, persistence and security only)
- ❌ Live web-search evaluation unless `WEB_SEARCH_PROVIDER` and a key are configured (reported as skipped)
- ❌ OCR, embedding search and multi-turn conversation coverage (features not implemented yet)

### Test results (2026-12-06, final)

Backend:

```
tests/test_health.py       4 passed
tests/test_auth.py        11 passed
tests/test_documents.py   10 passed
tests/test_crud.py        12 passed
tests/test_agent.py       35 passed
tests/test_skills.py      47 passed
tests/test_tools.py       60 passed   (59 + 1 Step 11 regression test)
tests/test_memory.py      12 passed
tests/test_harness.py     17 passed
──────────────────────────────
TOTAL                    206 passed
```

Harness evaluation suite (`python -m app.harness.runner --suite all`):

```
Total: 60  Passed: 59  Failed: 0  Skipped: 1
Pass rate (passed / executed): 100.00%
Average duration: 306.1 ms
Report: backend/reports/harness/harness-20261205T163802Z-468.md
```

Frontend (`cd frontend && npm test`):

```
Test Files  10 passed (10)
     Tests  39 passed (39)
```

Integration (`python tests/e2e_step8.py` against a live backend):

```
SUMMARY: 40 passed, 0 failed, 40 checks
```

Step 9 memory verification (`python tests/e2e_memory.py`):

```
SUMMARY: 24 passed, 0 failed, 24 checks
```

TypeScript strict check and `vite build` also pass; the only build notice is
Vite's advisory about the ~845 kB main chunk. See
[system-test-results.md](docs/testing/system-test-results.md),
[harness-test-results.md](docs/testing/harness-test-results.md),
[integration-test-results.md](docs/testing/integration-test-results.md) and
[memory-test-results.md](docs/testing/memory-test-results.md).

## Final Submission Package (Step 12)

All final deliverables are consolidated under `docs/final-submission/`:

| Deliverable | File |
|---|---|
| Final project report | [StudyX-Final-Project-Report.md](docs/final-submission/StudyX-Final-Project-Report.md) |
| Technical user manual (illustrated) | [StudyX-User-Manual.md](docs/final-submission/StudyX-User-Manual.md) |
| PowerPoint presentation (18 slides) | [StudyX-Final-Presentation.pptx](docs/final-submission/StudyX-Final-Presentation.pptx) |
| Presentation script | [StudyX-Presentation-Script.md](docs/final-submission/StudyX-Presentation-Script.md) |
| Bilingual speaker notes (per slide) | [StudyX-Presentation-Speaker-Notes.md](docs/final-submission/StudyX-Presentation-Speaker-Notes.md) |
| Live demonstration guide | [StudyX-Live-Demo-Guide.md](docs/final-submission/StudyX-Live-Demo-Guide.md) |
| Defense question bank | [StudyX-Defense-Questions.md](docs/final-submission/StudyX-Defense-Questions.md) |
| Mock defense Q&A (simulated panel) | [StudyX-Mock-Defense-QA.md](docs/final-submission/StudyX-Mock-Defense-QA.md) |
| Submission checklist | [submission-checklist.md](docs/final-submission/submission-checklist.md) |
| 18 consolidated chapters | `docs/final-submission/01`–`18` |
| Real UI screenshots | `docs/final-submission/assets/` |

The report and manual use only verified results. Presentation slide layout was
validated with zero issues, and every slide has speaker notes. Replace the
`[Student Name]` and `[Supervisor Name]` placeholders before submission.

## Development Status

- **Current Phase:** Final documentation, report, and presentation complete (Step 12)
- **Next Step:** Awaiting further instructions
- **Last Updated:** 2026-12-06

## License

University project — for educational purposes only.
