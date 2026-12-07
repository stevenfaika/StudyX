# 5. System Architecture
## 5.1 Architectural Style
StudyX is a six-layer monolithic web application with a pluggable agent
subsystem. All layers share one repository and, at demonstration time, one
backend process. Separation is logical: each layer has a defined responsibility
and calls only the layer beneath it. This avoids microservice operations while
preserving boundaries that can be tested and explained.

| Layer | Responsibility | Principal technology |
|---|---|---|
| 1. Frontend | Authenticated single-page interface, forms, charts, API calls. | React 18, TypeScript, Vite 6.0.7, Tailwind, React Router, Recharts, Axios, React Hook Form, Lucide. |
| 2. API | Routing, validation, CORS, authentication, error envelope. | FastAPI, Pydantic v2. |
| 3. Business logic | Document, resource, and authentication services; persistence orchestration. | Python services and repositories. |
| 4. AI agent | Intent classification, skill selection, memory, prompts, validation, logging. | Custom orchestrator, registries, managers. |
| 5. Data | Relational schema and transactional access. | SQLAlchemy 2.0 async, aiosqlite, SQLite, 16 tables. |
| 6. LLM integration | Provider-neutral text generation. | `LLMProvider`, mock and OpenAI-compatible providers. |

The frontend never accesses SQLAlchemy, and the API never calls a provider
directly. Language-model use is confined to skills inside the agent layer.
## 5.2 Frontend Structure
```text
frontend/src/
├── components/   layout and reusable UI primitives
├── context/      authentication and toast providers
├── features/     agent result and workflow components
├── hooks/        shared behaviour hooks
├── layouts/      authenticated application shell
├── pages/        route-level pages
├── services/     typed API clients per domain
├── types/        shared TypeScript contracts
└── utils/        formatting helpers
```

Public routes are login and registration. A protected branch wrapped by
`ProtectedRoute` and `AppLayout` contains dashboard, assistant, homework, notes,
flashcards, test preparation, planner, progress, documents, settings, and
harness, with a not-found fallback. The shell provides a collapsible sidebar, a
mobile drawer, a top bar with document search and task notifications, and a
profile menu. Generation is agent-first through `POST /api/v1/agent/chat`; list,
edit, download, review, delete, and attempt operations use REST endpoints. The
Axios client attaches the bearer token and logs out globally on 401.
## 5.3 Backend Structure
```text
backend/app/
├── main.py        app construction, CORS, handlers, router registration
├── core/          settings and security helpers
├── database/      engine, session factory, schema initialisation
├── models/        SQLAlchemy tables
├── schemas/       Pydantic request and response models
├── repositories/  persistence queries
├── services/      authentication, document, resource services
├── routers/       auth, documents, resources, agent_chat, memory, harness
├── agent/         orchestrator, registries, classifier, prompts, providers
│   ├── skills/    six study skills plus general fallback
│   ├── tools/     nine tools
│   ├── providers/ mock and OpenAI-compatible providers
│   └── memory/    manager, policies, schemas, repository
├── harness/       runner, evaluator, scenarios, metrics, reports
└── utils/         shared errors and helpers
```

Startup initialises the database through the FastAPI lifespan, and every router
is registered explicitly. Application errors become a JSON envelope containing
`detail` and `error_code`; unexpected exceptions become a generic internal-error
response without exposing stack traces.
## 5.4 Data Flow
1. A React page calls a typed function in `frontend/src/services/`.
2. Axios sends JSON or multipart data with a bearer token.
3. CORS middleware checks the origin against `FRONTEND_ORIGINS`.
4. The router validates the payload with a Pydantic schema.
5. A service or repository performs the required database work.
6. If reasoning is needed, the service calls the agent orchestrator, which
   classifies, retrieves memories, selects a skill, and executes it; the skill
   composes a prompt, calls tools, and calls the configured provider.
7. The orchestrator validates the result and writes an execution-log row.
8. FastAPI serialises a Pydantic response model and the page updates state.

Document upload writes a per-user file and its metadata; text is extracted on
demand by the document tools when a skill or document question needs it.
## 5.5 Component Diagram
```mermaid
flowchart TD
    subgraph FE["Frontend"]
        UI["React pages"] --> AX["Axios clients"]
    end
    subgraph BE["FastAPI process"]
        CORS["CORS middleware"] --> RT["API routers"]
        RT --> SV["Services and repositories"]
        RT --> OR["Agent orchestrator"]
        RT --> HR["Evaluation harness"]
        OR --> SK["Skills"]
        OR --> MM["Memory manager"]
        OR --> PM["Prompt manager and validator"]
        SK --> TL["Tools"]
        SK --> LLM["LLM provider"]
        SV --> DB["SQLAlchemy session"]
        MM --> DB
        TL --> DB
        HR --> OR
    end
    AX -->|"HTTP JSON and bearer token"| CORS
    DB --> SQ[("SQLite: 16 tables")]
    TL --> FS[("Per-user uploads")]
    LLM -.-> EXT["Mock or external provider"]
    TL -.-> WEB["Optional web search"]
```
## 5.6 Agent Pipeline at a High Level
| Stage | Action | Deterministic |
|---|---|---|
| 1 | Validate and normalise the message. | Yes |
| 2 | Classify into one of nine intents. | Yes |
| 3 | Select the skill supporting the intent. | Yes |
| 4 | Retrieve relevance-scored, user-scoped memories. | Yes |
| 5 | Compose the prompt with fenced context. | Yes |
| 6 | Execute the skill, tools, and provider generation. | No |
| 7 | Validate response structure and sources. | Yes |
| 8 | Return the final response. | Yes |
| 9 | Persist an execution log without failing the request. | Yes |

Only stage 6 depends on generated text. Full contracts, error paths, and the
sequence diagram are in `06-agent-architecture.md`.
## 5.7 Data Model and Runtime Topology
The database groups sixteen tables into identity (`users`, `user_profiles`),
documents (`study_documents`, `document_chunks`), study artefacts
(`homework_sessions`, `notes`, `flashcard_sets`, `flashcards`, `quizzes`,
`quiz_questions`, `quiz_attempts`), planning and progress (`study_plans`,
`study_tasks`, `learning_progress`), and agent state (`agent_memories`,
`agent_execution_logs`). Student records are scoped by `user_id` foreign keys,
directly or through a parent record, with cascade deletion; document references
use `SET NULL` where an artefact should survive deletion of its source. Final
checks found no foreign-key violations and no orphan rows.

```mermaid
flowchart LR
    B["Browser"] -->|"localhost:5173"| V["Vite dev server"]
    V -->|"/api with CORS"| U["Uvicorn FastAPI: 8000"]
    U --> D[("SQLite file")]
    U --> F[("uploads/user_id")]
    U -.->|"only if configured"| P["LLM endpoint"]
```
Development uses Vite on port 5173 and Uvicorn on port 8000. `npm run build`
emits static assets that any static server may host while the API remains on
Uvicorn. The repository contains no containerisation or reverse-proxy
configuration. Runtime settings are read from `backend/.env`.
## 5.8 CORS and Authentication
CORS is configuration-driven. `FRONTEND_ORIGINS` is a comma-separated list of
explicit origins; wildcards are avoided. The middleware permits GET, POST, PUT,
PATCH, DELETE, and OPTIONS; allows `Authorization`, `Content-Type`, and `Accept`;
exposes `Content-Disposition`; and caches preflight for ten minutes. Credentials
are enabled only when no wildcard origin is configured. An omitted origin is
blocked by the browser at preflight.

Authentication uses bearer tokens. Passwords are hashed with bcrypt at cost
factor 12. Tokens are signed with HS256 and expire after 60 minutes. A FastAPI
dependency resolves the current user for protected routes. The client stores the
token locally, attaches it through an Axios interceptor, and logs out on 401;
403 responses appear as permission messages. Every domain query is scoped by the
authenticated user identifier. Harness execution adds an administrator allow-list
gate, with the earliest registered account as bootstrap administrator only when
the list is empty.
