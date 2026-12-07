# StudyX – AI-Powered Study Partner

## Final Project Report

**Project title:** StudyX – AI-Powered Study Partner for Homework Help, AI Notes, Flashcards, and Test Preparation

**Project type:** University final-year software engineering project

**Repository:** `D:\Trae\StudyX`

**Document version:** 1.0

**Date:** 6 December 2026

---

## Abstract

StudyX is a full-stack web application that supports university students with
homework explanations, structured study notes, flashcards, practice tests,
personalised study planning, progress analysis, document management, and an
open-ended AI study assistant. The system is built as a six-layer monolithic
web application with a pluggable AI agent subsystem: a React/TypeScript
frontend, a FastAPI backend, an asynchronous SQLAlchemy data layer over SQLite,
and an Agent Orchestrator that routes requests through nine intents, six custom
skills, nine tools, a prompt manager, and a persistent memory service.

A configurable LLM provider boundary allows the same agent to run against a
deterministic MockProvider (the default) or an OpenAI-compatible provider. A
dedicated Harness Engineering subsystem evaluates the real application
components — routing, skills, tools, memory, security boundaries, output
structure, and earlier-stage regressions — and produces timestamped JSON and
Markdown reports that preserve previous runs.

The implementation was verified in Step 11 of the project. At the time of this
report, the backend suite passes 206 automated tests, the frontend passes 39
component/integration tests, the production build succeeds, 95 live HTTP
end-to-end checks pass, the database shows no foreign-key or orphan-row
violations, and the harness runs 60 scenarios with 59 passes, 0 failures, and
1 justified skip (web search is not configured). The report states clearly
which capabilities are complete, which are intentionally limited, and which
were not evaluated because no external model provider was available.

---

## Table of Contents

1. [Introduction](#chapter-1-introduction)
2. [Requirements Analysis](#chapter-2-requirements-analysis)
3. [System Design](#chapter-3-system-design)
4. [System Implementation](#chapter-4-system-implementation)
5. [Testing and Evaluation](#chapter-5-testing-and-evaluation)
6. [User Manual](#chapter-6-user-manual)
7. [Conclusion and Future Work](#chapter-7-conclusion-and-future-work)

---

# Chapter 1: Introduction

## 1.1 Background

University study combines several activities that are individually simple but
collectively difficult to organise: reading lecture material, solving problem
sets, summarising content, memorising concepts, practising under exam
conditions, and deciding what to study next. Digital tools exist for each
activity, but they are usually disconnected. A student may keep notes in one
application, flashcards in another, a calendar in a third, and use a general
chatbot for explanations that has no knowledge of the student's own materials
or progress.

StudyX was conceived as an integrated study workspace for a single student. It
combines document ingestion, AI-assisted content generation, spaced-repetition
flashcards, quiz practice, study planning, progress analytics, and
personalisation behind one authenticated interface. The project was developed
incrementally across twelve documented stages, from requirements analysis to
final quality assurance.

## 1.2 Problem Statement

Students face five recurring problems:

1. **Limited access to step-by-step help.** When a student is stuck on a
   problem, generic answer services often provide only the final answer.
2. **Time-consuming manual summarisation.** Converting lecture slides and
   textbooks into structured notes and revision material is repetitive.
3. **Ineffective revision.** Without a scheduling mechanism, students revise
   what they already know and neglect weak topics.
4. **Poor exam preparation.** Practice questions are scarce, and feedback is
   delayed.
5. **Low visibility of progress.** Students cannot easily see which topics
   they have mastered and which need attention.

Existing general-purpose chatbots address some of these problems but introduce
new ones: they are unaware of the student's documents, do not persist learning
progress, provide no structured artifacts such as flashcards or quizzes, and
offer no way to verify that the underlying system behaves reliably or securely.

## 1.3 Motivation

The project was motivated by three goals:

- **Practical value.** Build something a student could genuinely use for a
  semester, not a demonstration of a single API call.
- **Engineering depth.** Demonstrate a complete software engineering lifecycle:
  requirements, architecture, detailed design, implementation, testing,
  security review, and documentation.
- **AI-agent engineering.** Explore a maintainable alternative to a single
  monolithic prompt: a modular agent with a registry of skills and tools, a
  provider abstraction, memory, and an automated evaluation harness.

## 1.4 Project Objectives

The primary objective is to deliver an integrated, reliable AI study partner
for individual students. The objectives are decomposed as follows:

| ID | Objective | Status |
|---|---|---|
| O1 | Provide homework help with step-by-step explanations | Implemented |
| O2 | Generate structured study notes from pasted material or uploaded text documents | Implemented (deterministic mock; real LLM optional) |
| O3 | Generate and review spaced-repetition flashcards | Implemented |
| O4 | Generate, answer, auto-grade, and review practice quizzes | Implemented |
| O5 | Create study plans with daily tasks and completion tracking | Implemented |
| O6 | Analyse learning progress and weak topics | Implemented |
| O7 | Manage uploaded study documents with metadata search and secure downloads | Implemented |
| O8 | Provide an open-ended AI tutor/assistant | Implemented (general-question skill) |
| O9 | Personalise responses using persistent memories and a personalization toggle | Implemented |
| O10 | Evaluate the agent automatically with real components and honest reporting | Implemented via Harness Engineering |
| O11 | Enforce authentication, authorisation, and per-user data isolation | Implemented and tested |

Success criteria were defined as: all primary user workflows operate against
the real backend; automated suites pass without weakened assertions; the
harness reports accurate pass/fail/skip counts; and no private data or secrets
appear in reports. These criteria are evidenced in Chapter 5.

## 1.5 Scope

**In scope**

- Single-student accounts with email/password authentication.
- Eight functional modules: homework helper, AI notes, flashcards, test
  preparation, AI tutor, study planner, progress analysis, document management.
- Six custom agent skills, nine tools, nine intents, and a memory system.
- A harness that evaluates the real agent, skills, tools, memory, security, and
  regressions.
- Responsive web UI, user documentation, and automated tests.

**Out of scope**

- Multi-user classrooms, teacher dashboards, or social features.
- Native mobile applications.
- OCR for scanned PDFs, vector/embedding retrieval, and multi-turn
  conversational memory.
- Factual grading of AI answers by human or LLM judges.
- Production-grade operations such as horizontal scaling, rate limiting, and
  observability infrastructure.

## 1.6 Significance

StudyX demonstrates that a small, well-structured agent architecture can
deliver diverse study workflows without duplicating logic. It also shows that
AI features can be tested deterministically: by separating the provider from
the orchestration, the project verifies routing, data handling, security, and
persistence without depending on a paid model. For the author, the project
integrates full-stack development, asynchronous backend engineering, data
modelling, AI orchestration, security, and systematic quality assurance in one
artefact.

---

# Chapter 2: Requirements Analysis

## 2.1 Target Users

**Primary persona — Alex, second-year undergraduate.** Studies three technical
courses, prepares for midterms and finals, keeps lecture PDFs and typed notes,
and wants one place to ask questions, revise, and plan. Comfortable with web
applications but not with prompt engineering.

**Secondary persona — part-time student.** Has limited study time and needs a
planner that converts goals into daily tasks and highlights weak topics.

**Administrator/developer persona.** Runs the harness, inspects reports, and
configures the LLM and search providers. This role is not a separate user
account type; it is controlled by an email allow-list for harness execution.

## 2.2 Functional Requirements

| ID | Requirement | Module |
|---|---|---|
| FR-01 | Register with display name, email, and password; reject duplicate emails | Authentication |
| FR-02 | Log in and receive a JWT; reject invalid credentials | Authentication |
| FR-03 | Access protected routes only with a valid token | Authentication |
| FR-04 | View and edit profile information | Settings |
| FR-05 | Upload PDF/TXT/MD documents up to 20 MB; extract PDF text | Documents |
| FR-06 | List, search by metadata, download, and delete own documents | Documents |
| FR-07 | Ask a homework question and receive a structured explanation | Homework |
| FR-08 | Persist homework sessions and expose recent sessions | Homework |
| FR-09 | Generate structured notes from material; save, edit, and list notes | AI Notes |
| FR-10 | Generate flashcard sets; review cards with spaced-repetition boxes | Flashcards |
| FR-11 | Generate quizzes; answer, submit, auto-grade, and review attempts | Test Preparation |
| FR-12 | Create study plans with daily tasks; complete/delete tasks | Study Planner |
| FR-13 | View progress aggregates, topic mastery, and weak topics | Progress |
| FR-14 | Chat with the agent; display intent, selected skill, and provider | AI Chat |
| FR-15 | Classify requests into nine intents and select the correct skill | Agent |
| FR-16 | Execute nine tools with validation, timeouts, and user scoping | Agent |
| FR-17 | Save, list, edit, and delete personal memories; toggle personalization | Memory |
| FR-18 | Inject only relevant, non-sensitive memories into a response | Memory |
| FR-19 | Prevent any user from reading another user's data | Security |
| FR-20 | Run harness scenarios by category or individually; produce reports | Harness |
| FR-21 | Restrict harness execution to administrators | Harness |
| FR-22 | Display real harness results, metrics, and failures in the UI | Harness |

## 2.3 Non-Functional Requirements

| ID | Requirement | Verification |
|---|---|---|
| NFR-01 | Backend responds to simple reads within a few hundred milliseconds locally | Measured 15–50 ms medians |
| NFR-02 | Agent requests complete quickly under the deterministic provider | Measured 32–69 ms warm |
| NFR-03 | Passwords stored with a slow salted hash | bcrypt cost 12, verified |
| NFR-04 | Tokens expire and invalid tokens are rejected | JWT 60 min; 401 checks |
| NFR-05 | All resource access is scoped to the authenticated user | Cross-user E2E checks |
| NFR-06 | Uploads validate type and size; stored names are non-guessable | E2E and code review |
| NFR-07 | Reports contain no passwords, tokens, or private data | Report scan |
| NFR-08 | Code is modular, typed, and consistent with project conventions | Architecture review |
| NFR-09 | The UI provides loading, error, and empty states | Component and browser checks |
| NFR-10 | The application runs independently on Windows/macOS/Linux with Python and Node | Startup verification |
| NFR-11 | Tests are reproducible and use isolated databases | Dedicated test DBs |
| NFR-12 | Unavailable external services are reported honestly | Web-search skip |

## 2.4 Use Cases

**UC-1 Register and log in.** A visitor creates an account, receives a token,
and is redirected to the dashboard. Duplicate emails are rejected.

**UC-2 Homework help.** A student submits a problem; the orchestrator
classifies it as `homework_help`, selects HomeworkHelperSkill, persists the
session, and returns an explanation with structured metadata.

**UC-3 Notes generation.** A student pastes material or references a document;
AINotesSkill produces structured notes, which are saved and can be reopened
and edited.

**UC-4 Flashcard review.** A student generates a set, studies a card, flips it,
and records a review that advances its spaced-repetition box.

**UC-5 Quiz practice.** A student generates a quiz, answers multiple-choice and
true/false questions, submits, receives a score and explanations, and sees the
attempt in history and progress analytics.

**UC-6 Study planning.** A student enters goals and exam dates; StudyPlannerSkill
creates a plan with daily tasks; the student completes or deletes tasks.

**UC-7 Document question.** A student uploads a document and asks a question;
the document tool searches extracted chunks within the student's own data.

**UC-8 Personalisation.** A student enables personalization and saves a
preference; later requests report that a memory was used. Disabling
personalization stops memory injection.

**UC-9 Harness evaluation.** An administrator opens the Harness Dashboard, runs
a category, and reviews real results and a downloadable report.

## 2.5 System Requirements

- Python 3.11 or newer (verified on 3.13.12).
- Node.js 18 or newer (verified on 22.14.0) with npm.
- Modern browser (Chromium, Firefox, or Edge).
- No external database server required; SQLite is file-based.
- Network access is not required for the default MockProvider.

## 2.6 Acceptance Criteria

The project is accepted when: every primary workflow in UC-1 to UC-9 works
against the real backend; protected endpoints reject anonymous requests;
cross-user access fails; uploads enforce type and size; the harness produces
accurate, timestamped reports; all automated suites pass; the production build
succeeds; and known limitations are documented honestly. Chapter 5 records the
verification of each criterion.

---

# Chapter 3: System Design

## 3.1 Overall Architecture

StudyX is a six-layer monolithic web application with a pluggable agent
subsystem. A monolith was chosen deliberately: it keeps deployment simple for a
course project, while internal boundaries keep the agent independently
testable.

```mermaid
flowchart TB
  subgraph FE[Frontend Layer]
    UI[React 18 + TypeScript + Tailwind]
    RT[React Router + Auth Guard]
    SV[Service layer: Axios clients]
  end
  subgraph API[API Layer]
    FA[FastAPI routers]
    SC[Pydantic schemas]
    ER[Error handling]
  end
  subgraph BL[Business Logic Layer]
    AS[Auth service]
    DS[Document service]
    MS[Memory service]
    HS[Harness service]
  end
  subgraph AG[AI Agent Layer]
    OR[Agent Orchestrator]
    SR[Skill Registry]
    TR[Tool Registry]
    PM[Prompt Manager]
    MM[Memory Manager]
  end
  subgraph DL[Data Layer]
    SA[SQLAlchemy 2 async]
    DB[(SQLite 16 tables)]
    FS[(Upload storage)]
  end
  subgraph LLM[LLM Provider Boundary]
    MP[MockProvider]
    OP[OpenAI-compatible]
  end
  UI --> RT --> SV --> FA
  FA --> SC --> AS
  FA --> DS
  FA --> HS
  FA --> OR
  OR --> SR --> TR
  OR --> PM
  OR --> MM --> MS
  AS --> SA
  DS --> SA
  DS --> FS
  HS --> SA
  MS --> SA
  SA --> DB
  OR --> MP
  OR --> OP
```

**Design principles**

1. **Single responsibility per layer.** Routers validate and delegate; services
   implement workflows; repositories/models handle persistence.
2. **Open/closed agent.** New skills and tools register through decorators
   without modifying the orchestrator.
3. **Provider isolation.** The orchestrator never imports a vendor SDK
   directly; it uses a provider interface.
4. **User scoping by construction.** Every user-owned query includes the
   authenticated `user_id`.
5. **Observability with a privacy boundary.** Executions are logged with intent,
   skill, status, timing, provider and model, a truncated prompt, and the raw
   model output; credentials are never logged, and prompt retention/redaction is
   documented as future work.

## 3.2 Frontend Architecture

The frontend is a single-page application built with React 18, TypeScript,
Vite, and Tailwind CSS. Routing is handled by React Router with a protected
layout: unauthenticated visitors are redirected to `/login`. Authentication
state is stored in `localStorage` and restored on startup; Axios attaches the
bearer token and normalises errors.

The code is organised into:

- `src/pages/` — Dashboard, Assistant, Homework, Notes, Flashcards, Test Prep,
  Planner, Progress, Documents, Settings, Harness, Login, NotFound.
- `src/components/` — layout (sidebar, top bar, mobile drawer), UI primitives,
  charts, cards, dialogs.
- `src/services/` — typed API clients per domain.
- `src/context/` — authentication context.
- `src/test/` — Vitest + React Testing Library suites.

Each data page implements loading, error, and empty states. The dashboard
composes several independent requests and degrades gracefully if one fails.

## 3.3 Backend Architecture

The backend is a FastAPI application organised into:

- `app/routers/` — auth, documents, resources (homework, notes, flashcards,
  quizzes, planner, progress, agent catalog, logs), agent chat, memory, harness.
- `app/services/` — business workflows and ownership checks.
- `app/repositories/` — data access for complex aggregations.
- `app/models/` — SQLAlchemy models.
- `app/schemas/` — Pydantic request/response contracts.
- `app/agent/` — orchestrator, providers, skills, tools, prompts, memory.
- `app/harness/` — evaluation subsystem.
- `app/core/` — configuration and security utilities.

All endpoints except registration, login, health, the public skill catalogue,
and the root metadata require a valid bearer token. Errors use a consistent
`{detail, error_code}` envelope.

## 3.4 AI Agent Architecture

The Agent Orchestrator implements a nine-step pipeline for each chat request:

1. Validate the request payload.
2. Classify the intent (nine categories, rule-based with confidence).
3. Select the skill that supports the intent.
4. Retrieve relevant memories when personalization is enabled.
5. Compose the prompt and tool context.
6. Execute the skill (which may call registered tools).
7. Validate the structured response.
8. Return the response with metadata (intent, skill, provider, warnings).
9. Log the execution for auditing and harness evidence.

```mermaid
sequenceDiagram
  participant U as Student
  participant A as API /agent/chat
  participant O as Orchestrator
  participant R as Skill Registry
  participant T as Tool Registry
  participant M as Memory Service
  participant P as LLM Provider
  U->>A: message + token
  A->>O: handle(user_id, message)
  O->>O: validate + classify intent
  O->>R: select skill
  O->>M: retrieve relevant memories (if enabled)
  O->>P: compose + complete prompt
  O->>R: execute skill
  R->>T: execute tool(s) as needed
  T-->>R: structured result
  R-->>O: skill result
  O->>O: validate response
  O->>A: AgentResult
  A-->>U: response + intent/skill/provider
```

The provider boundary exposes a small interface (`complete`/`complete_json`
semantics) implemented by MockProvider and an OpenAI-compatible provider.
MockProvider returns deterministic text and refuses to invent content that
requires a real model; those cases raise `SkillUnavailableError`, which reaches
the user as actionable guidance.

## 3.5 Custom Skills

Six custom skills implement the study workflows, plus a GeneralQuestionSkill
used as the safe fallback for tutor, document, and general questions.

| Skill | Intent(s) | Main behaviour | Persistence |
|---|---|---|---|
| HomeworkHelperSkill | homework_help | Step-by-step explanation and final answer | homework_sessions |
| AINotesSkill | generate_notes | Structured notes from material | notes |
| FlashcardSkill | generate_flashcards | Card generation with SRS boxes | flashcard_sets, flashcards |
| TestPrepSkill | test_preparation | Quiz generation and grading support | quizzes, quiz_questions, quiz_attempts |
| StudyPlannerSkill | create_study_plan | Plan and daily tasks | study_plans, study_tasks |
| ProgressAnalysisSkill | analyze_progress | Aggregates, mastery, weak topics | learning_progress |
| GeneralQuestionSkill | tutor/document/general | Conversational fallback | agent_execution_logs |

## 3.6 Tool Integration

Nine tools are available to skills through the ToolRegistry. Each tool declares
a name, description, Pydantic input schema, a timeout, and error behaviour.
Tools never accept a `user_id` from the model; the orchestrator injects the
authenticated user context, which prevents prompt-driven cross-user access.

The tools are: `pdf_reader`, `document_search`, `calculator`, `web_search`,
`flashcard_tool`, `quiz_generator`, `study_plan_tool`, `progress_db`, and
`file_manager`. `web_search` reports itself as unavailable when no provider is
configured, and the harness records it as skipped rather than passed.

## 3.7 Memory Architecture

The memory subsystem stores student preferences, goals, and study context. It
provides creation, listing, editing, deletion, and relevance-based retrieval.
Retrieval is lexical (token overlap plus recency and importance), not
embedding-based. Only memories owned by the authenticated user are considered.
The service rejects secrets (passwords, keys, tokens) and instruction-override
content at the API boundary. Personalization can be disabled per user, in which
case no memories are injected and the agent reports `memories_used = 0`.

## 3.8 Database Design

The database contains sixteen tables. Every user-owned table carries a
`user_id` foreign key to `users`; cascade rules keep dependent rows consistent.

```mermaid
erDiagram
  users ||--|| user_profiles : has
  users ||--o{ study_documents : owns
  study_documents ||--o{ document_chunks : contains
  users ||--o{ homework_sessions : owns
  users ||--o{ notes : owns
  users ||--o{ flashcard_sets : owns
  flashcard_sets ||--o{ flashcards : contains
  users ||--o{ quizzes : owns
  quizzes ||--o{ quiz_questions : contains
  quizzes ||--o{ quiz_attempts : records
  users ||--o{ study_plans : owns
  study_plans ||--o{ study_tasks : contains
  users ||--o{ learning_progress : tracks
  users ||--o{ agent_memories : owns
  users ||--o{ agent_execution_logs : produces
```

Key entities: `users` (credentials, profile link), `user_profiles`
(personalization flag and preferences), `study_documents`/`document_chunks`
(upload metadata and optional stored text units), `homework_sessions`, `notes`,
`flashcard_sets`/`flashcards` (front, back, SRS box, due date), `quizzes`/
`quiz_questions`/`quiz_attempts` (content, answers, score), `study_plans`/
`study_tasks`, `learning_progress` (per-topic mastery), `agent_memories`
(category, content, importance, last-used timestamp), and `agent_execution_logs`
(intent, skill, status, duration, provider, model, and a truncated prompt plus
raw output).

## 3.9 Security Design

- Passwords hashed with bcrypt (cost 12); the hash is never returned.
- JWT (HS256, 60-minute expiry) validated on every protected request.
- Resource ownership is checked in the service layer, not only in the UI.
- Uploads: allow-list (`pdf`, `txt`, `md`), 20 MB streamed limit, UUID storage
  names, per-user directories, ownership checks on download.
- Input validation through Pydantic on every endpoint.
- Agent tools receive only server-injected user context, never model-supplied
  identifiers.
- Harness execution is restricted to an administrator allow-list; anonymous
  reads are rejected.
- Reports are generated from redacted run data and scanned for secrets.
- CORS is restricted to configured origins; credentials are not enabled for a
  wildcard origin.

Residual security risks are documented in Chapter 5 and in the security report.

---

# Chapter 4: System Implementation

## 4.1 Development Environment

| Component | Version / tool |
|---|---|
| Operating system | Windows 11 (development), cross-platform code |
| Language (backend) | Python 3.13.12 |
| Language (frontend) | TypeScript 5.x on Node.js 22.14.0 |
| Backend framework | FastAPI, Uvicorn |
| ORM / driver | SQLAlchemy 2.0 async, aiosqlite |
| Validation | Pydantic v2 |
| Frontend framework | React 18, Vite 6.0.7 |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Testing | pytest + pytest-asyncio; Vitest + React Testing Library |
| Harness | Custom Python package under `app/harness` |

## 4.2 Technologies and Frameworks

FastAPI was selected for its typed request/response contracts, async support,
and automatic OpenAPI documentation. Async SQLAlchemy allows non-blocking
database access without introducing a separate database server. SQLite keeps
the project self-contained and easy to demonstrate. React with TypeScript
provides a component model suited to a multi-page study workspace while
catching integration errors at compile time.

## 4.3 Frontend Implementation

The frontend implements an authenticated shell with a responsive sidebar and
top bar. Pages are grouped by feature and share UI primitives (cards, buttons,
badges, alerts, dialogs, charts). Each page's data access is isolated in a
service module, which keeps endpoint paths and payload shapes in one place.

Key implementation details:

- A protected layout redirects unauthenticated users to `/login`.
- The authentication context restores sessions from a stored token and
  invalidates them on 401 responses that carried a token.
- Forms use React Hook Form with client-side validation that mirrors backend
  constraints.
- The assistant renders agent metadata (intent, skill, provider) and supports
  retry on failure.
- Document upload validates extension and size before calling the API.
- The Harness page polls a run until completion and renders real metrics,
  category summaries, scenario rows, and failure details.
- Loading skeletons, empty states, and error alerts are implemented per page.

## 4.4 Backend Implementation

Routers are thin: they parse and validate input, obtain the current user, and
call a service. Services enforce ownership and orchestrate persistence.
Repositories handle aggregations such as dashboard statistics and progress
mastery. Database sessions are provided per request and closed automatically.

Authentication uses bcrypt for hashing and `python-jose` for JWT. Tokens carry
the user id and an expiry; the dependency layer resolves the user and rejects
invalid or expired tokens with 401. Registration creates the user and the
profile row together.

Document upload streams the file in chunks, enforces the size limit while
writing, sanitises the original filename for metadata, and stores the file
under a UUID name in a per-user directory. Upload itself persists metadata
only; text is extracted on demand by the document tools (PyMuPDF for PDFs,
paragraph units for text and Markdown) when a skill or document question needs
it. Downloads check ownership before returning a file.

## 4.5 Database Implementation

The database is initialised at application startup: metadata creates missing
tables, and an idempotent migration adds the Step 9 memory columns to existing
installations. Foreign keys and indexes support user-scoped queries. The
harness never uses the developer database; each run creates a temporary SQLite
file and deletes it afterwards unless retention is requested.

## 4.6 AI Agent Implementation

The orchestrator is provider-agnostic. It builds a prompt from a versioned
template, injects safe context (selected memories, document excerpts when
relevant), calls the provider, and validates the skill output against a schema.
Unexpected exceptions are converted into structured failures; internal details
are not leaked to students. Execution metadata is recorded for auditing and
harness evidence.

## 4.7 Six Custom Skills

1. **HomeworkHelperSkill** validates the question, composes a step-by-step
   explanation, extracts a final answer, and persists a session.
2. **AINotesSkill** requires meaningful source material and returns structured
   sections, key points, and a summary; notes can be saved and edited.
3. **FlashcardSkill** produces question/answer pairs with SRS boxes; generation
   from a topic alone is refused under MockProvider.
4. **TestPrepSkill** produces quizzes, supports answer submission, grades
   multiple-choice and true/false questions, and stores attempts.
5. **StudyPlannerSkill** creates plans and daily tasks from goals, available
   time, and exam dates.
6. **ProgressAnalysisSkill** aggregates quiz attempts, task completion, and
   mastery estimates to identify strong and weak topics.

## 4.8 Nine Tools

The tool layer isolates side effects and external dependencies:

- `pdf_reader` extracts text from a user's PDF.
- `document_search` searches extracted chunks within the user's documents.
- `calculator` evaluates whitelisted arithmetic safely.
- `web_search` delegates to a configured provider or reports unavailability.
- `flashcard_tool`, `quiz_generator`, `study_plan_tool`, and `progress_db`
  provide structured persistence operations to skills.
- `file_manager` validates paths and manages stored files.

Each tool has a declared schema and timeout; failures are converted into
typed errors that the orchestrator can explain to the student.

## 4.9 Harness Engineering

The harness package contains a scenario registry, dataset loader, assertions,
evaluator, metrics calculator, report generator, run store, and runner. Each
scenario executes real application code against an isolated temporary
database. Scenarios are grouped into seven categories: routing, skills, tools,
memory, security, output, regression.

The runner supports a full suite, a category, or a single scenario. It writes a
JSON report and a Markdown report with a unique run id, environment metadata,
provider mode, per-scenario results, category summaries, failure details, and
skip explanations. Previous reports are preserved. The API exposes run,
list, detail, and report endpoints; execution is restricted to administrators.

## 4.10 Frontend/Backend Integration

Integration is contract-first: Pydantic response models define the shapes the
frontend consumes, and frontend services mirror them with TypeScript types.
The API prefix `/api/v1` is used for feature endpoints, while authentication
and health live under `/api`. Axios normalises errors into a consistent shape
used by all pages. The frontend build and the backend run independently; CORS
is configured for the frontend origin.

---

# Chapter 5: Testing and Evaluation

## 5.1 Testing Methodology

Testing followed a layered strategy:

- **Unit tests** for services, skills, tools, authentication, and harness
  components.
- **Integration tests** over real HTTP against a dedicated database.
- **System tests** for security boundaries, database integrity, and complete
  workflows.
- **Frontend component/integration tests** with mocked network contracts.
- **Live browser smoke tests** against the real Vite and FastAPI stack.
- **Non-functional measurements** for latency, upload handling, harness
  duration, and bundle size.

Tests use isolated databases; the developer database is not modified. No test
assertion was weakened to make an implementation pass.

## 5.2 Unit and Integration Results

| Suite | Result |
|---|---|
| Backend `pytest -q` | **206 passed, 0 failed** (85.90 s final run) |
| Frontend `npm test -- --run` | **10 files / 39 tests passed** (187.28 s) |
| Production build | **Success** (36.63 s) |

Backend breakdown: health 4, auth 11, documents 10, CRUD 12, agent 35, skills
47, tools 60, memory 12, harness 17.

The first backend run after an attempted fix failed one provider-error test,
revealing a regression that would have leaked internal text. The fix was
narrowed, and the full suite passed. This is documented as BUG-11-002.

## 5.3 End-to-End Results

| Check | Result |
|---|---|
| `tests/e2e_step8.py` (real HTTP) | **40 / 40** |
| `tests/e2e_memory.py` (real HTTP) | **24 / 24** |
| Step 11 system probe | **31 / 31** |
| Live browser registration → dashboard | PASS |
| Live browser harness routing run | PASS (10/10, 100%) |
| Live browser page smoke test | PASS (9/9 pages) |

The live scripts verified authentication, documents, uploads/downloads,
notes, flashcards, quizzes, planner, progress, memory personalization, and
cross-user isolation. A ~1.85 MB text upload/download round-trip succeeded.

## 5.4 AI Agent Evaluation

The harness evaluated nine intents, six skills, nine tools, memory, security,
output structure, and regressions:

```
Total: 60   Passed: 59   Failed: 0   Skipped: 1
Pass rate (passed / executed): 100.00%
Average duration: 306.1 ms
Provider: mock
Run: harness-20261205T163802Z-468
```

The single skip is `web_search_reports_unavailable`: no search provider is
configured, so the tool reports unavailability. Skipped scenarios are excluded
from the pass-rate denominator rather than counted as passes.

Intent mapping was verified independently:

| Intent | Selected skill | Result |
|---|---|---|
| homework_help | homework_helper | correct |
| generate_notes | ai_notes | correct (refuses without material) |
| generate_flashcards | flashcards | correct (refuses without material) |
| test_preparation | test_prep | correct (refuses without material) |
| tutor_question | general_question | correct (documented fallback) |
| create_study_plan | study_planner | correct |
| analyze_progress | progress_analysis | correct |
| document_question | general_question | correct (documented fallback) |
| general_question | general_question | correct |

## 5.5 Security Testing

Practical checks confirmed:

- Passwords stored as bcrypt `$2b$12` hashes, no plaintext.
- Missing, invalid, and expired tokens return 401.
- Cross-user reads and writes return 403/404 across every resource family.
- Harness execution returns 403 for non-administrators; anonymous requests
  return 401.
- SQL-injection payloads are rejected or treated as literal search text.
- No raw HTML sinks in the frontend; agent markdown renders as escaped text.
- Bearer-header authentication means classic CSRF does not apply.
- Uploads reject unsupported types and oversized files; traversal is blocked.
- Harness reports contain no passwords, tokens, or private data.
- Prompt-injection and instruction-override attempts are neutralised or
  rejected.

Residual risks: no rate limiting or account lockout; no security headers; the
default `SECRET_KEY` must be replaced; development mode echoes SQL statements
locally; harness run results are readable by authenticated users (no private
data, and execution remains admin-only).

## 5.6 Performance Testing

Measurements on a shared developer laptop, with the deterministic provider:

| Operation | Observation |
|---|---|
| Health endpoint | ~10.6 ms mean |
| Login (bcrypt cost 12) | ~459.9 ms mean |
| Simple reads | ~26–53 ms mean (medians 15–45 ms) |
| Agent chat (mock) | 32–69 ms warm |
| 1.85 MB upload / download | 58–75 ms / 59–69 ms |
| Harness full suite | 18 s wall, 306.1 ms per scenario |
| Frontend bundle | 845.54 kB JS (243.78 kB gzip) |

These are indicative local measurements, not service-level benchmarks. Login
cost is intentionally high because of password hashing. The bundle exceeds
Vite's advisory threshold; route-level code splitting is recommended future
work.

## 5.7 Known Limitations

1. MockProvider is the default; no real LLM answer quality was evaluated.
2. Intent classification is rule-based and may fall back on unusual phrasing.
3. The harness validates structure, routing, persistence, and security, not
   factual correctness.
4. Web search is unavailable without configuration.
5. Document-management search covers metadata only; there is no OCR or vector
   search.
6. Memory retrieval is lexical, not embedding-based.
7. Conversation turns are not persisted as multi-turn history.
8. Harness run results are readable by any authenticated user.
9. Responsive behaviour was verified with component tests and CSS review, not
   physical devices.
10. No rate limiting, account lockout, or security headers.
11. Development SQL echo; default secret must be changed for deployment.

---

# Chapter 6: User Manual

The full illustrated manual is provided in
[`StudyX-User-Manual.md`](StudyX-User-Manual.md). Its summary follows.

## 6.1 Installation

1. Install Python 3.11+ and Node.js 18+.
2. Backend: `cd backend`, copy `.env.example` to `.env`, set a long random
   `SECRET_KEY`, run `pip install -r requirements.txt`, then
   `python -m uvicorn app.main:app --reload --port 8000`.
3. Frontend: `cd frontend`, copy `.env.example` to `.env.local`, run
   `npm install`, then `npm run dev`.
4. Open the printed frontend URL (default `http://localhost:5173`).

The database and its tables are created automatically on first startup.

## 6.2 Registration and Login

Open the application, choose “Create account”, enter a display name, a valid
email, and a password of at least six characters. After registration you are
signed in and redirected to the dashboard. Returning users sign in on the same
screen.

## 6.3 Dashboard

The dashboard summarises the daily study situation: greeting, study summary,
weekly task completion, quick actions (upload a document, ask StudyX), and
recent activity. Empty states appear for a new account.

## 6.4 AI Chat

Open “AI Study Assistant”, type a question, and send it. The response displays
the answer plus the detected intent, the skill that handled it, and the
provider (`mock` by default). Empty messages are blocked; failures show a retry
action.

## 6.5 Homework Helper

Enter the problem, optionally choose subject and difficulty, and submit. The
response contains step-by-step reasoning and a final answer; the session is
saved for later review.

## 6.6 AI Notes

Paste study material (or reference an uploaded text/PDF), provide a title or
topic, and generate notes. Review the structured output, save it, and reopen it
from the saved list to edit.

## 6.7 Flashcards

Create a set from material, open it, flip each card, and record a review. The
spaced-repetition box advances based on your rating. Sets and cards persist.

## 6.8 Test Preparation

Enter material or select a subject, generate a quiz, answer multiple-choice and
true/false questions, and submit. The score, correct answers, and explanations
are shown, and the attempt appears in history and progress analytics.

## 6.9 Study Planner

Enter goals, available time, and exam dates, then generate a plan. The planner
shows a week view with daily tasks; complete or delete tasks to track progress.

## 6.10 Progress Analysis

Open “Progress Analysis” to see average quiz score, quiz performance, study
activity, topic mastery, and strong/weak topics. Data comes from real quiz
attempts and completed tasks.

## 6.11 Document Management

Upload a PDF, TXT, or MD file up to 20 MB. Documents can be searched by name,
course tag, or topic tag, downloaded, and deleted. Deleting removes the stored
file and metadata.

## 6.12 Personalisation

In Settings, enable or disable personalization, add memories (preferences,
goals, study context), edit or delete them, and observe that relevant memories
are used only when personalization is enabled. Secrets and instruction-override
content are rejected.

## 6.13 Harness Dashboard

Administrators can open “Harness” and run all scenarios or one category. The
dashboard shows totals, pass rate, failed/skipped counts, category summaries,
scenario details, and failure explanations. Reports can be downloaded. This
page is for evaluation and does not affect student data.

---

# Chapter 7: Conclusion and Future Work

## 7.1 Project Achievements

StudyX delivers an integrated study workspace with eight modules, backed by a
modular AI agent, persistent memory, and a dedicated evaluation harness. The
implementation meets its primary objectives: students can ask questions,
generate notes, create and review flashcards, practise quizzes, plan study, see
progress, manage documents, and personalise the assistant. Security boundaries
are enforced server-side and verified by cross-user tests. The harness turns
“the agent seems to work” into measurable, repeatable evidence.

## 7.2 Limitations

The project is intentionally scoped as a single-user, locally deployable
application with a deterministic default provider. It does not evaluate real
LLM answer quality, perform OCR or semantic retrieval, persist conversational
turns, or include production operations features. These constraints are
documented rather than hidden, and the harness reports unavailability honestly.

## 7.3 Future Improvements

1. Integrate a real LLM provider and add an LLM-judge or human evaluation track.
2. Add embedding-based document and memory retrieval.
3. Add OCR for scanned PDFs and richer chunking strategies.
4. Persist multi-turn conversations and allow follow-up questions.
5. Add rate limiting, account lockout, and security headers.
6. Restrict harness read endpoints to administrators.
7. Add route-level code splitting to reduce the bundle size.
8. Conduct usability testing on real tablets and phones.
9. Add CI to run backend, frontend, harness, and build checks on every change.
10. Add observability (structured logs, metrics, tracing) for deployment.

## 7.4 Final Conclusion

StudyX demonstrates that a small, well-structured AI agent architecture can
support a broad set of study workflows without sacrificing testability or
security. The project combines full-stack engineering, asynchronous data
access, agent orchestration, memory, and systematic evaluation in a single
coherent artefact. It is ready for a university demonstration with the
documented conditions: the default provider is deterministic, web search is
unavailable unless configured, and harness evidence concerns structure,
routing, persistence, and security rather than factual accuracy.

---

## Appendix A: Evidence Index

- Backend tests: `backend/reports/pytest_step11_final.log`
- Harness CLI: `backend/reports/harness_step11_final.log`
- Harness report: `backend/reports/harness/harness-20261205T163802Z-468.json` / `.md`
- E2E: `backend/reports/e2e_step8_step11.log`, `backend/reports/e2e_memory_step11.log`
- System probe: `backend/reports/system_qa_step11.log`
- Database: `backend/reports/db_integrity_step11.log`
- Performance: `backend/reports/performance_step11.log`
- Frontend: `frontend/test_step11.log`, `frontend/build_step11.log`
- Full QA documentation: `docs/testing/`

## Appendix B: Document Map

- Consolidated submission documents: `docs/final-submission/01`–`18`
- Test plan, cases, results, bug log, security and performance reports:
  `docs/testing/`
- Architecture and detailed design: `docs/architecture/`, `docs/detailed-design/`
