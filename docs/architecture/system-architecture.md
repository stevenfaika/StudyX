# System Architecture

## 1. Architecture Overview

StudyX is a **six-layered monolithic web application** with a pluggable AI agent subsystem. All tiers live in a single repository but are cleanly separated so that each can be tested, swapped, or replaced independently.

```
┌─────────────────────────────────────────────────────────────────────────┐
│  Frontend Layer  (React + TypeScript + Vite + Tailwind + Recharts)       │
│  SPA served by Vite dev server / built as static assets                 │
└────────────────────────────┬────────────────────────────────────────────┘
                             │ HTTP/JSON (fetch / axios)
┌────────────────────────────▼────────────────────────────────────────────┐
│  API Layer  (FastAPI)                                                   │
│  Route handlers · Pydantic validation · CORS · Auth stubs               │
└────────────────────────────┬────────────────────────────────────────────┘
                             │ calls services
┌────────────────────────────▼────────────────────────────────────────────┐
│  Business Logic Layer  (Python services)                                │
│  DocumentService · HomeworkService · NotesService · FlashcardService   │
│  QuizService · PlannerService · ProgressService                         │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
          ┌──────────────────┴──────────────────┐
          ▼                                      ▼
┌────────────────────────────┐     ┌────────────────────────────────────────┐
│  AI Agent Layer            │     │  Data Layer                          │
│  Orchestrator · Skills     │     │  SQLAlchemy · SQLite                 │
│  Tool Registry · Memory    │     │  (16 tables, single .db file)        │
│  Prompt Manager            │     │                                      │
└───────────────┬────────────┘     └────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  LLM Integration Layer                                                  │
│  LLMProvider abstract interface · MockProvider · OpenAICompatibleProvider│
└─────────────────────────────────────────────────────────────────────────┘
```

### Key design properties

- **Monolith, not microservices.** A single Python process hosts FastAPI, the agent runtime, and the database connection pool. This keeps deployment trivial (one command to start) and matches the scope of a university demo.
- **Layered dependency direction.** Each layer may only call the layer immediately below it. The Frontend never talks to SQLAlchemy directly; the API never imports an LLM provider directly — it always goes through the agent or service layers.
- **Agent subsystem is a dependency, not a hard requirement.** The Business Logic Layer can fall back to deterministic behavior (e.g., rule-based spaced repetition) if the agent is unavailable.

---

## 2. Layer-by-Layer Responsibilities

### 2.1 Frontend Layer

| Concern | Technology | Notes |
|---------|------------|-------|
| UI framework | React 18 + TypeScript | SPA, functional components, hooks |
| Build tool | Vite | Fast HMR; production build emits static assets |
| Styling | Tailwind CSS + Lucide React | Utility-first; no CSS-in-JS libraries |
| Routing | React Router | Hash-based or browser history |
| State management | React Context + `useReducer` (or Zustand, minimal) | No Redux — state surface is small |
| HTTP client | Axios (thin wrapper around `fetch`) | Centralized `baseURL`, error interceptor, token stub |
| Charts | Recharts | For progress dashboard |
| Forms | Controlled components + optional Zod validation | Keep it simple |

**Page structure (planned):**
- `/` — Dashboard (overview + weak-topic highlights)
- `/documents` — Document Management (upload, tag, search, delete)
- `/homework` — AI Homework Helper
- `/notes` — AI Notes Generator + inline editor
- `/flashcards` — Flashcard list + study mode
- `/quizzes` — Test Preparation (create + take + review)
- `/planner` — Study Planner (exam entry + daily plan)
- `/progress` — Progress Analysis dashboards
- `/tutor` — Persistent AI Tutor chat

### 2.2 API Layer

Built on FastAPI. Every request passes through three gates before reaching a service:

1. **CORS middleware** — allows only the frontend origin during dev; tightened for prod.
2. **Pydantic request model validation** — FastAPI rejects bad payloads automatically with a 422.
3. **Service call** — the route handler constructs the request object and delegates to a Business Logic service; it does not contain domain logic.

Error responses follow a consistent envelope:
```json
{ "detail": "human-readable message", "error_code": "HW_VALIDATION_001" }
```

### 2.3 Business Logic Layer

A flat collection of stateless Python service classes. Examples:

| Service | Responsibilities |
|---------|-----------------|
| `DocumentService` | Validate upload, save file to disk, extract text (calls Agent), assign course/topic tags |
| `HomeworkService` | Receive problem, retrieve similar past solutions from Memory Manager, call agent, persist session |
| `NotesService` | Generate structured notes from document text (calls AINotesSkill), persist, handle inline-edit merges |
| `FlashcardService` | Generate flashcards from notes/doc, handle "I forgot/remembered" → update SRS intervals |
| `QuizService` | Generate quiz from documents, auto-grade MCQ/TF, persist results, update mastery |
| `PlannerService` | Accept exam list, run priority + balancing algorithm, persist plan/tasks |
| `ProgressService` | Aggregate data from Memory Manager into mastery scores + chart-ready datasets |

Services are **stateless**; all persistent state lives in the Data Layer or Memory Manager. Services call the Agent Layer only when AI reasoning is required — pure CRUD goes straight to SQLAlchemy.

### 2.4 AI Agent Layer

The heart of the system. Five collaborating components plus one entry-point:

| Component | Role |
|-----------|------|
| **Agent Orchestrator** | Entry point. Classifies intent, picks a skill, coordinates execution pipeline. |
| **Skill Registry** | Catalog of all registered skills with metadata. Supports decorator-based registration. |
| **Tool Registry** | Catalog of callable tools (PDF parser, SRS calculator, etc.) with Pydantic I/O schemas. |
| **Memory Manager** | SQLAlchemy-backed read/write of persistent state + optional semantic retrieval. |
| **Prompt Manager** | Loads prompt templates from files, injects context, returns ready-to-send strings. |
| **LLM Provider** | Abstract interface; Mock (deterministic) or OpenAI-compatible (real API). |

Full execution flow in [agent-architecture.md](agent-architecture.md).

### 2.5 Data Layer

SQLAlchemy 2.0 async engine + SQLite. All models are declared once; a single `declarative_base()` is used. Database file path configurable via `DATABASE_URL` env variable (default `./data/studyx.db`).

Schema details and ER diagram in [database-design.md](database-design.md) and [er-diagram.mmd](er-diagram.mmd).

### 2.6 LLM Integration Layer

Abstract class:
```python
class LLMProvider(ABC):
    @abstractmethod
    def complete(self, prompt: str) -> str: ...
    @abstractmethod
    def complete_with_system(self, system: str, user: str) -> str: ...
```

Concrete implementations:
- `MockLLMProvider` — returns deterministic canned responses (based on a hash of the input) for reproducible unit tests and demo fallback.
- `OpenAICompatibleProvider` — calls any OpenAI-compatible endpoint (OpenAI, local Ollama, etc.). Configurable model, temperature, max tokens.

Provider selected via `LLM_PROVIDER` env variable.

---

## 3. Cross-Cutting Concerns

### 3.1 Error Handling

| Layer | Strategy |
|-------|----------|
| Frontend | Axios interceptor catches non-2xx, shows user-friendly toast; preserves exact `error_code` for debugging |
| API | FastAPI exception handlers translate Python exceptions into the standard envelope |
| Business Logic | Services raise typed exceptions (`ValidationError`, `AgentUnavailableError`, `DocumentNotFoundError`) |
| Agent | Orchestrator wraps skill execution in `try/except`, logs full traceback to `agent_execution_logs`, returns a "sorry, please try again" response |
| LLM | Provider catches timeouts/HTTP errors, raises `LLMProviderError` with provider name; Orchestrator catches this and falls back to mock or cached response |

### 3.2 Logging

All agent execution writes a row to `agent_execution_logs` table (see [database-design.md](database-design.md)). Each log captures:
- Input intent, selected skill, tool calls, prompts sent to LLM, raw LLM output, final response, duration, and any exception.

This gives full traceability for debugging and for the evaluator to audit agent behavior.

### 3.3 Configuration

All environment-specific values live in a `.env` file at the project root. Example keys:

```
DATABASE_URL=sqlite:///./data/studyx.db
LLM_PROVIDER=mock
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=sk-...
LLM_API_BASE=https://api.openai.com/v1
MAX_UPLOAD_SIZE_MB=20
DAILY_STUDY_HOURS_DEFAULT=3
```

`.env` is in `.gitignore`; `llm_api_key` never touches version control.
