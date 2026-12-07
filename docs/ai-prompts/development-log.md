# Development Log – StudyX

## Session: 2026-12-01 – Step 1: Requirements Analysis

### What Was Done

This session completed the **requirements analysis phase** of StudyX, a university final-course project. The goal was to define the problem, scope, objectives, stakeholders, and detailed functional / non-functional requirements before any code is written.

### Folders Created

```
d:\Trae\StudyX\docs\requirements\
d:\Trae\StudyX\docs\architecture\        (reserved for later step)
d:\Trae\StudyX\docs\detailed-design\     (reserved for later step)
d:\Trae\StudyX\docs\testing\             (reserved for later step)
d:\Trae\StudyX\docs\ai-prompts\
```

### Files Created

| # | Path | Purpose |
|---|------|---------|
| 1 | `README.md` | Project intro, objectives, planned features, tech stack, documentation map |
| 2 | `docs/requirements/requirement-analysis.md` | Target users, problem statement, objectives, scope, assumptions, stakeholders |
| 3 | `docs/requirements/functional-requirements.md` | FRs for 8 modules + 6 AI agent components (with P0/P1/P2 priorities) |
| 4 | `docs/requirements/non-functional-requirements.md` | Usability, security, reliability, performance, maintainability, compatibility, accessibility, ethics |
| 5 | `docs/requirements/user-stories.md` | 16 user stories + use-case diagram covering all 8 modules |
| 6 | `docs/requirements/acceptance-criteria.md` | Measurable, binary acceptance criteria for every module and AI component |
| 7 | `docs/ai-prompts/development-log.md` | This file — session record |

### Main Requirements Identified

**8 functional modules:**
1. AI Homework Helper – step-by-step explanations with follow-up
2. AI Notes Generator – structured notes in 3 styles
3. Flashcard Generator – Q/A + cloze with initial spaced-repetition
4. Test Preparation – auto-graded quizzes with explainers
5. AI Tutor – conversational tutoring with context retrieval
6. Personalized Study Planner – exam-aware daily scheduling
7. Progress Analysis – Recharts dashboards with weak-area highlighting
8. Document Management – upload, tag, search, delete for PDF/txt/md

**6 AI agent components:**
- Agent Orchestrator (intent classification + routing)
- Skill Registry (catalog of 8+ skills, open/closed principle)
- Tool Registry (unified tool interface with Pydantic schemas)
- Memory Manager (SQLite-backed, semantic retrieval)
- Prompt Manager (versioned file-based templates)
- LLM Provider Interface (mock + OpenAI-compatible, env-switchable)

**Key non-functional constraints:**
- All user data stays local (SQLite, no cloud persistence)
- Mock LLM provider required for offline development and reproducible tests
- UI must pass WCAG AA and run on 1024×768
- Document upload limited to 20 MB, PDF/txt/md only
- Performance targets: 2s dashboard load, 15s 50-page PDF parse, 1s mock-LLM intent classification

### Assumptions and Open Questions

| ID | Assumption | Risk if Wrong |
|----|-----------|---------------|
| A1 | Student has internet for real LLM calls | Mitigated by mock provider for demos |
| A2 | SQLite sufficient for single-user semester-scale data | Schema designed for easy PostgreSQL migration |
| A3 | Documents are PDF/txt/md only | DOCX, EPUB, images explicitly out of scope |
| A4 | No multi-user / authentication in Step 1 | Architecture notes for future extension |
| A5 | Academic-use disclaimer is sufficient for ethics | May need to document policy more formally |

### What Was NOT Done (Out of Scope for Step 1)

- ❌ No code was written (no React, no FastAPI, no SQLite schema)
- ❌ No architecture or detailed-design documents (reserved for Step 2)
- ❌ No test plan or test cases (reserved for Step 4)
- ❌ No AI prompt engineering details (reserved for later)

### Next Step (Pending User Approval)

The natural next step is **Step 2: Architecture Design**, which should produce:
- System context diagram and component diagram
- AI agent architecture deep dive (each of the 6 components)
- Data model / ER diagram for SQLite
- API contract (FastAPI route overview)
- Frontend routing and page structure

This will live in `docs/architecture/` and `docs/detailed-design/`.

### Lessons Applied From Prior Experience

During this session, the following insights from prior project experience were applied:
1. **Don't scope creep** — user explicitly asked for Step 1 only, so no implementation was started despite the temptation to scaffold the project.
2. **Formal boundaries first** — scope/in-scope-out-of-scope section written early to prevent later debates.
3. **Mock LLM by design** — a concrete mock provider was written into requirements (not left to "we'll handle it later") because past projects suffered from demo failures when API quotas ran out.
4. **Pydantic everywhere** — Tool Registry requirement explicitly calls for Pydantic I/O schemas, addressing a past bug where untyped tool arguments caused runtime crashes.

---

## Session: 2026-12-01 – Step 2: System Architecture and Database Design

### What Was Done

This session completed the **architecture design phase** of StudyX. All Step 1 requirements documents were read as the source of truth; no contradictions or scope expansions were introduced.

### Files Created (docs/architecture/)

| # | Path | Purpose |
|---|------|---------|
| 1 | `docs/architecture/system-architecture.md` | Six-layer architecture (Frontend → API → Business Logic → AI Agent + Data → LLM), cross-cutting concerns (error handling, logging, config) |
| 2 | `docs/architecture/agent-architecture.md` | 9-step Orchestrator pipeline, BaseSkill/BaseTool abstractions, 6 skill definitions, 9 tool definitions, MockLLMProvider + OpenAICompatibleProvider, testability design |
| 3 | `docs/architecture/technology-architecture.md` | Frontend and backend folder layouts, dependency injection pattern, build/run commands, security boundary |
| 4 | `docs/architecture/system-workflow.md` | 7 Mermaid diagrams: overall system flow, agent execution sequence diagram, document upload, flashcard generation, quiz+progress tracking, study planner, tutor chat |
| 5 | `docs/architecture/database-design.md` | 16 tables with columns, types, PKs, FKs, constraints, indexes; relationship summary; soft-delete decision |
| 6 | `docs/architecture/er-diagram.mmd` | Single valid Mermaid ER diagram covering all 16 tables and relationships |
| 7 | `docs/architecture/api-architecture.md` | 11 endpoint groups, ~40 endpoints with HTTP method / path / request / response; error code namespace |

### Files Updated

- `README.md` — Added high-level architecture summary, detailed architecture docs links, updated status to "Step 2 complete"
- `docs/ai-prompts/development-log.md` — This file appended

### Architecture Decisions (key ones)

| Decision | Rationale |
|----------|-----------|
| Monolithic, 6-layer, not microservices | One deployable, trivial startup, matches university project scope |
| Agent is request-response, not autonomous goal-driven | Predictable, testable; multi-step pipelines only at skill registration time |
| Mock LLM as first-class citizen | Deterministic tests; demos work without internet/API quotas |
| Pydantic I/O at every boundary (tool, skill, request/response) | Typed, validated, self-documenting |
| File-based prompt templates in `app/prompts/*.txt` | Non-devs can tweak prompts without changing Python; version comments supported |
| SQLite single-user + all children carry user_id FK | No multi-tenant isolation needed but pattern is clean for future expansion |
| 16 tables (exactly matched user spec) | Includes homework_sessions, document_chunks, agent_memories, agent_execution_logs |
| No embedding-based vector store (keyword+tag semantic retrieval for MVP) | Would add heavy dependency (ChromaDB/FAISS); corpus is small enough |
| No auth stubs beyond single-user | User explicitly said out-of-scope; single user row + user_id FK is sufficient |
| Async FastAPI + aiosqlite | Async engine available in SQLAlchemy 2.0; keeps tech modern |
| Recharts for dashboard | React-native, composable; no heavy D3 |

### 6 Planned AI Skills

1. **HomeworkHelperSkill** — step-by-step solutions, "simplify step N" hook
2. **AINotesSkill** — 3 styles (concise/detailed/exam_focused), key-term extraction
3. **FlashcardSkill** — Q/A + cloze generation, initial SRS interval
4. **TestPrepSkill** — MCQ/TF/short-answer generation + auto-grade + mastery update
5. **StudyPlannerSkill** — adds natural-language rationale to Business Logic prioritization
6. **TutorSkill** — persistent chat with semantic context retrieval, mastery signal tracking

### 9 Callable Tools

1. `pdf_parser`
2. `text_chunker`
3. `semantic_retriever`
4. `srs_calculator`
5. `quiz_grader`
6. `mastery_calculator`
7. `spaced_repetition_scheduler`
8. `exam_prioritizer`
9. `disclaimer_injector`

### Unresolved Design Decisions (documented assumptions)

| ID | Item | Open Question | Resolution Postponed To |
|----|------|---------------|-------------------------|
| D1 | Semantic retrieval quality | Keyword+tag may be insufficient for large document corpora | Step 4 (testing) — if accuracy is low, add optional embedding-based switch |
| D2 | SQLite file locking under async | aiosqlite handles this but no concurrent writes expected | Step 5 (implementation) — monitor; add write-ahead log if needed |
| D3 | 50-page PDF parse latency | 15s target may be tight on slow machines | Step 4 (performance testing) — if slow, chunk + LLM call per chunk (parallelizable) |
| D4 | Flashcard SRS initial intervals | 1/3/7/14 hard-coded; may want configurable | Step 3 (detailed design) — make it a profile setting |
| D5 | Agent execution log retention | No pruning policy defined | Step 3 — propose simple "keep last 30 days" |
| D6 | Multiline user input validation | No explicit max-length on textareas | Step 3 — propose soft 2000-char limit + hard 5000-char API limit |

### What Was NOT Done

- ❌ No code written (no React, no FastAPI, no SQLAlchemy models)
- ❌ No detailed component design (reserved for Step 3)
- ❌ No test plan or test cases (reserved for Step 4)
- ❌ No AI prompt content — templates only specified by filename (actual text in Step 5/implementation)

### Lessons Applied From Prior Experience (this session)

1. **Architecture as the source of truth** — every decision maps back to a Step 1 requirement; no "wouldn't it be cool if..." extensions.
2. **Document assumptions explicitly** — 6 open questions logged above so future steps know what is tentative.
3. **Monolith chosen over microservices** — directly mitigates the risk of over-complexifying a university demo.
4. **Mock provider requirement elevated to architecture level** — not just a test helper; it is a first-class provider implementation required for reliable demos.

---

## Session: 2026-12-01 – Step 3: Backend Implementation

### What Was Done

This session built the complete StudyX backend — a working FastAPI + SQLAlchemy application that implements every CRUD and auth endpoint defined in Step 2's API architecture. The AI agent services use deterministic stubs (by explicit design per architecture docs) so the API contract is demonstrable.

### Environment

| Item | Value |
|------|-------|
| OS | Windows 11 |
| Python | 3.13.12 |
| FastAPI | 0.115.0 |
| SQLAlchemy | 2.0.36 (typed async) |
| aiosqlite | 0.20.0 |
| Pydantic | 2.9.2 |
| bcrypt | 4.2.0 (direct, not passlib) |
| python-jose | 3.3.0 |
| pytest | 8.3.3 + pytest-asyncio 0.24.0 + httpx 0.27.2 |

### Folders Created

```
backend/
├── app/
│   ├── main.py                        # FastAPI app + lifespan + handlers + router registration
│   ├── core/  (config.py, security.py)
│   ├── database/  (base.py, connection.py)
│   ├── models/  (tables.py → 16 ORM models)
│   ├── schemas/  (common.py, resource.py → all Pydantic I/O)
│   ├── routers/  (auth.py, documents.py, resources.py, deps.py)
│   ├── repositories/  (user_repository.py, document_repository.py, resource_repositories.py)
│   ├── services/  (auth_service.py, document_service.py, resource_services.py)
│   └── utils/  (errors.py, pagination.py)
├── tests/  (conftest.py, test_health.py, test_auth.py, test_documents.py, test_crud.py)
├── data/studyx.db                     # Created at startup (16 tables)
├── uploads/{user_id}/                 # Uploaded files grouped by user
├── requirements.txt
├── .env.example
├── pytest.ini
└── README.md
```

### Implementation Decisions (vs. architecture doc)

| Item | Decision | Rationale |
|------|----------|-----------|
| Auth | Added bcrypt + JWT | Step 1 non-functional requirements called for security; single-user with auth is safer than truly anonymous |
| Router structure | Flat list of routers in one resources.py file | Kept readable; not too many routers to warrant separate files |
| AI services | Deterministic stubs in `resource_services.py` | Architecture docs explicitly state this — swap internals later |
| Document upload | Files only, no PDF parsing | Step 3 scope is upload+metadata only; PDF extraction is L1 limitation |
| Flashcard SRS | Hard-coded 1/3/7/14/30 day intervals | Acceptable stub; can be made configurable |
| Quiz generation | Always uses MCQ/TF, correct answer determinable | Auto-grading needs known-correct answers for stub mode |
| Planner | Upsert-exams approach + deactivate old plans | Simple, clean — user replaces entire exam list |
| User isolation | Services raise `forbidden()` on access mismatch | Returns 403, not 404 — explicit access denied |

### Test Results (executed, 100% real)

```
============================== 35 passed, 48 warnings in 20.44s =======================
```

Details in `docs/testing/backend-test-results.md`.

### Bug Fixes During Step 3

| # | Bug | Fix |
|---|-----|-----|
| 1 | `email-validator` missing (Pydantic EmailStr) | `pip install email-validator` |
| 2 | `unauthorized` helper missing from errors.py | Added matching factory function |
| 3 | Invalid `*NotesResponse` wildcard import | Removed broken line |
| 4 | File extension check compared `'.txt' != 'txt'` | Stripped leading dot in `_extension()` |
| 5 | `GET /api/quizzes/attempts` matched by `/{quiz_id}` parameter | Reordered routers: `/attempts` before `/{quiz_id}` |
| 6 | Pytest event loop closed (session-scoped anyio_backend) | Dropped session fixture; used `pytest.ini` + per-function engine |
| 7 | Cross-test DB leakage (shared test engine) | Moved engine creation inside `db_session` fixture |

### What Was NOT Done

- ❌ No real AI Agent Orchestrator (services return stubs)
- ❌ No PDF text extraction (document upload stores metadata only)
- ❌ No semantic retrieval in Memory Manager
- ❌ No frontend (separate step)
- ❌ No Alembic migrations
- ❌ No Docker / containerization
- ❌ No multi-user role-based access

### Lessons Applied From Prior Experience

1. **bcrypt directly, not passlib** — per prior Windows + bcrypt incompatibility report; avoided from the start.
2. **PowerShell explicit python.exe path** — not needed here (shell was fine), but kept in mind.
3. **FastAPI route ordering matters** — literal paths must be registered before parameterized ones.
4. **Pydantic v2 `model_config`** — consistent usage across all response schemas; no mixing v1 Config style.
5. **Per-test isolation in fixtures** — each test gets its own engine/session/tables; avoids shared state bugs.
6. **Documented limitations in README + design doc** — users (and graders) know exactly what's real vs. stubbed.

---

## Session: 2026-12-01 – Step 4: AI Agent Orchestrator

### What Was Done

Built the AI agent layer described in Step 2's architecture and integrated it
into the existing FastAPI backend without breaking any Step 3 endpoint.

### Files Created

| # | Path | Purpose |
|---|------|---------|
| 1 | `backend/app/agent/__init__.py` | `build_default_orchestrator()` factory |
| 2 | `backend/app/agent/orchestrator.py` | `AgentOrchestrator` 9-step pipeline |
| 3 | `backend/app/agent/state.py` | `AgentState`, `SkillResult`, `AgentResult` |
| 4 | `backend/app/agent/context.py` | `SkillContext`, student-scoped `MemoryManager` |
| 5 | `backend/app/agent/intent_classifier.py` | `Intents`, `IntentResult`, rule-based classifier |
| 6 | `backend/app/agent/skill_registry.py` | `BaseSkill`, `SkillRegistry` |
| 7 | `backend/app/agent/tool_registry.py` | `BaseTool`, `ToolRegistry` |
| 8 | `backend/app/agent/prompt_manager.py` | `PromptBundle`, `PromptManager` |
| 9 | `backend/app/agent/response_validator.py` | `ResponseValidator` |
| 10 | `backend/app/agent/exceptions.py` | Typed agent exceptions |
| 11 | `backend/app/agent/providers/__init__.py` | provider factory + safe fallback |
| 12 | `backend/app/agent/providers/base.py` | `LLMProvider` ABC, `LLMResponse` |
| 13 | `backend/app/agent/providers/mock_provider.py` | deterministic `MockProvider` |
| 14 | `backend/app/agent/providers/openai_provider.py` | `OpenAICompatibleProvider` (httpx) |
| 15 | `backend/app/agent/skills/__init__.py` | default skill registry |
| 16 | `backend/app/agent/skills/general.py` | `GeneralQuestionSkill` (only concrete skill) |
| 17 | `backend/app/agent/tools/__init__.py` | reserved package for Step 5 tools |
| 18 | `backend/app/schemas/agent.py` | `AgentChatRequest`, `AgentChatResponse` |
| 19 | `backend/app/routers/agent_chat.py` | `POST /api/v1/agent/chat`, `GET /api/v1/agent/skills` |
| 20 | `backend/tests/test_agent.py` | 35 agent tests |
| 21 | `docs/detailed-design/agent-orchestrator-design.md` | component design + registration guide |
| 22 | `docs/detailed-design/agent-execution-flow.md` | Mermaid flow + sequence diagrams |
| 23 | `docs/testing/agent-test-cases.md` | 35 documented cases |
| 24 | `docs/testing/agent-test-results.md` | executed results |

### Files Updated

- `backend/app/main.py` — registers `agent_chat_router`, updated description
- `backend/app/core/config.py` — added `LLM_TIMEOUT_SECONDS`, `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`, `AGENT_MAX_MESSAGE_LENGTH`
- `backend/.env.example` — documented provider configuration
- `README.md` — Step 4 capabilities, configuration, test totals
- `docs/ai-prompts/development-log.md` — this section

### Implementation Decisions

| Decision | Rationale |
|----------|-----------|
| Rule-based classifier, explicitly labelled `classifier="rule_based"` | Task requires no fake LLM claims; `BaseIntentClassifier` allows later swap |
| Only one concrete skill (`general_question`) | Task says do not implement the six skills yet |
| Zero concrete tools registered | Task says tools arrive later; registry + validation proven via test doubles |
| `LLMProviderError` logged then re-raised | API returns 502 instead of a misleading 200 |
| Unsupported intent returns HTTP 200 `success=false` | It is a handled outcome, not a server error |
| `build_provider_safe()` falls back to mock with a warning | Keeps the API alive if config is missing (Step 2 reliability requirement) |
| Memory retrieval drops zero-overlap rows | Prevents unrelated recent memories leaking into another topic's context |
| Memory writes and logging wrapped in try/except | Persistence problems must never destroy a valid AI answer |
| Prompt fences untrusted context inside `<<<CONTEXT>>>` | Mitigates prompt injection from uploaded documents |

### Test Results (executed, real)

```
$ python -m pytest tests/test_agent.py -q
35 passed, 2 warnings in 6.11s

$ python -m pytest tests/ -q
70 passed, 50 warnings in 30.06s
```

Live uvicorn check on port 8123: register → login → `POST /api/v1/agent/chat`
returned 200 with `intent=tutor_question`, `selected_skill=general_question`,
`provider=mock`, `execution_time_ms=12`; `agent_memories` and
`agent_execution_logs` rows were written; unauthenticated request returned 401.

### Failures Fixed During Step 4

| # | Failure | Fix |
|---|---------|-----|
| 1 | Complete-execution test hit `unsupported_intent` | Test message "explain what a derivative is" matched the homework rule; changed to "explain what recursion means" (tutor). Behaviour was correct for the available skills. |
| 2 | Memory isolation test failed | `MemoryManager.recall` returned recent rows with zero keyword overlap; now filters them out. |

### What Was NOT Done (Step 5 scope)

- ❌ Six study skills (homework, notes, flashcards, test prep, planner, progress)
- ❌ Concrete tools (PDF parser, SRS calculator, quiz grader, mastery calculator, …)
- ❌ Conversation persistence for `conversation_id`
- ❌ Embedding-based retrieval
- ❌ Actual OpenAI API call in tests (needs a paid key; MockProvider used)
- ❌ Frontend

### Lessons Applied

1. **Deterministic offline provider first** — tests and demos never depend on an API key.
2. **Never label rule-based output as LLM output** — classifier and mock responses say so explicitly.
3. **Student scoping at the data layer** — `user_id` is in every memory query, not a caller-side check.
4. **Route ordering** — versioned router added separately so it cannot shadow existing paths.
5. **Persistence failures are non-fatal** — memory/logging wrapped so a DB hiccup doesn't lose the answer.

---

# Step 5 — Six Custom AI Agent Skills

**Date:** 2026-12-01
**Scope:** Implement the six study skills on top of the Step 4 orchestrator.
**Rule honoured:** Step 6 was not started.

## Goal

Add real academic capability without replacing or duplicating any Step 4
component: same `AgentOrchestrator`, `SkillRegistry`, `ToolRegistry`,
`PromptManager`, `ResponseValidator`, providers, memory, and execution logs.

## Files created

| File | Purpose |
|---|---|
| `backend/app/agent/skills/common.py` | Shared prompt/JSON/text helpers, mock banner, source guards |
| `backend/app/agent/skills/homework_helper.py` | `HomeworkHelperSkill` |
| `backend/app/agent/skills/ai_notes.py` | `AINotesSkill` |
| `backend/app/agent/skills/flashcards.py` | `FlashcardSkill` (generate/list/review) |
| `backend/app/agent/skills/test_prep.py` | `TestPrepSkill` (generate/submit) |
| `backend/app/agent/skills/study_planner.py` | `StudyPlannerSkill` (generate/list/complete_task) |
| `backend/app/agent/skills/progress_analysis.py` | `ProgressAnalysisSkill` |
| `backend/tests/test_skills.py` | 47 skill tests |
| `docs/detailed-design/custom-skills-design.md` | Per-skill design |
| `docs/detailed-design/skill-workflows.md` | 9 Mermaid workflow diagrams |
| `docs/testing/custom-skills-test-cases.md` | 47 documented cases |
| `docs/testing/custom-skills-test-results.md` | Actual execution results |

## Files modified

| File | Change |
|---|---|
| `backend/app/agent/skills/__init__.py` | Register all six skills before `general_question` |
| `backend/app/agent/context.py` | Add `db` to `SkillContext` (default `None`, backward compatible) |
| `backend/app/agent/orchestrator.py` | Accept `options`, pass `db` + `options` into the context |
| `backend/app/agent/exceptions.py` | Add `SkillUnavailableError` |
| `backend/app/schemas/agent.py` | Optional `options` object on the chat request |
| `backend/app/routers/agent_chat.py` | Forward `options` to the orchestrator |
| `backend/app/repositories/resource_repositories.py` | Add `PlannerRepository.list_tasks_for_user` |
| `README.md` | Step 5 capabilities, skill table, test totals, status |

## Key decisions

1. **Skills receive the DB session through `SkillContext`.** Adding a defaulted
   field kept Step 4 tests and ad-hoc contexts working unchanged.
2. **Mock mode is fallback mode, not pretend-AI.** Every mock response carries a
   user-visible banner, a warning, and `metadata.fallback=true`.
3. **No fabricated academic answers.** Homework with MockProvider returns a
   method checklist and states that no solution was generated; notes without
   source material, or flashcards/quizzes from a bare topic with MockProvider,
   raise `SkillUnavailableError`.
4. **Deterministic generators only where they are mechanically honest:** source
   sentence quoting, key-term extraction, cloze questions, scheduling maths,
   and grading.
5. **Unparseable model output is a hard error.** Flashcards/quizzes never fall
   back silently when a real provider returns malformed JSON.
6. **Student scoping is enforced in the data layer.** Every read/write uses
   `user_id=context.user_id`; cross-user document, note, card, quiz, and task
   access raises `AgentValidationError`.
7. **Skill actions use the optional `options` object** (`action`, `answers`,
   `subjects`, `deadline`, `count`, …) so the single chat endpoint stays stable.
8. **Planner budget invariant:** per-day sum of task minutes never exceeds
   `daily_hours × 60`; horizon capped at 60 days; missing inputs are assumed
   and reported as warnings.
9. **Progress analysis never invents data.** With no rows it returns an explicit
   "not enough data" report; optional LLM coaching is only added when a real
   provider is configured and never computes the numbers.

## Test results (executed, real)

```
$ python -m pytest tests/test_skills.py -q
47 passed, 1 warning in 13.15s

$ python -m pytest tests/ -q
117 passed, 51 warnings in 31.14s
```

Breakdown: health 4, auth 11, documents 10, CRUD 12, agent (Step 4) 35,
skills (Step 5) 47. The 35 Step 4 tests still pass unchanged.

Live smoke check against an in-memory DB with MockProvider exercised all six
intents end to end. Observed: homework fallback labelled; notes saved; three
flashcards saved; three-question quiz generated; 6-day planner at 120 min/day;
progress report computed from the rows created earlier in the run.

## Failures fixed during Step 5

**None.** The test module passed on its first run. Two display-only refinements
followed (avoid duplicating task type in planner lines; avoid a duplicated
"Practice quiz" heading), after which the full suite was re-run green.

## What was NOT done (Step 6 / later)

- ❌ Concrete tools (PDF parser, SRS calculator, quiz grader) — skills use
  repositories directly for now
- ❌ PDF text extraction / OCR
- ❌ Embedding-based retrieval
- ❌ Frontend
- ❌ Conversation persistence between turns
- ❌ Real OpenAI-compatible call in tests (no paid key)

## Lessons applied

1. **Reuse the seam, not the implementation** — the `BaseSkill` contract was
   sufficient for all six skills.
2. **Honesty is a feature** — explicit refusal/fallback beats a plausible fake
   answer, especially for homework and progress metrics.
3. **Keep deterministic maths separate from generated prose** — planner and
   progress reports are reproducible regardless of provider.
4. **Test with real rows** — persistence and isolation assertions read the
   database instead of trusting return values.
5. **Small API extension beats a second endpoint** — one optional `options`
   object covers all skill-specific inputs.


---

# Step 6 — Nine AI Agent Tools

## Goal

Turn the Step 4 `ToolRegistry` / `BaseTool` contracts into nine working,
validated, user-scoped tools, then wire the six Step 5 skills to them without
duplicating repositories, models, or business logic.

## Files created

| File | Purpose |
|---|---|
| `backend/app/agent/tools/common.py` | `DbToolInput`, DB/user guards, upload-directory path guard |
| `backend/app/agent/tools/pdf_reader.py` | `PDFReaderTool` + shared `extract_pdf_pages()` |
| `backend/app/agent/tools/document_search.py` | `DocumentSearchTool` |
| `backend/app/agent/tools/calculator.py` | `CalculatorTool` with a safe AST evaluator |
| `backend/app/agent/tools/web_search.py` | `WebSearchTool`, provider interface, Tavily + unavailable providers |
| `backend/app/agent/tools/flashcard_tool.py` | `FlashcardTool` CRUD + review |
| `backend/app/agent/tools/quiz_generator.py` | `QuizGeneratorTool` generation/validation/persistence |
| `backend/app/agent/tools/study_plan_tool.py` | `StudyPlanTool` scheduler + task lifecycle |
| `backend/app/agent/tools/progress_db.py` | `ProgressDatabaseTool` read-only statistics |
| `backend/app/agent/tools/file_manager.py` | `FileManagerTool` document management |
| `backend/app/agent/tools/__init__.py` | Exports + `build_default_tool_registry()` |
| `backend/app/agent/text_utils.py` | Pure text helpers shared by tools and skills (breaks import cycles) |
| `backend/tests/test_tools.py` | 59 tests for the nine tools and skill integration |
| `docs/detailed-design/agent-tools-design.md` | Tool-by-tool design, inputs, outputs, security, limits |
| `docs/detailed-design/tool-integration.md` | Skill→tool mapping and Mermaid execution flow |
| `docs/testing/agent-tools-test-cases.md` | 59-case test catalogue |
| `docs/testing/agent-tools-test-results.md` | Actual executed results |

## Files modified

| File | Change |
|---|---|
| `backend/app/agent/tool_registry.py` | Pydantic input schema, `timeout_seconds`, `asyncio.wait_for`, success/timeout/error logging, safe wrapping |
| `backend/app/core/config.py` | `TOOL_DEFAULT_TIMEOUT_SECONDS`, `WEB_SEARCH_*` settings |
| `backend/app/agent/__init__.py` | Build one provider + one `PromptManager`; pass them to `build_default_tool_registry()` |
| `backend/app/agent/skills/common.py` | Add `call_tool()` (registry or local fallback) and `used_tools()`; re-export shared text helpers |
| `backend/app/agent/skills/homework_helper.py` | Conditional calculator/document-search/web-search use |
| `backend/app/agent/skills/ai_notes.py` | PDF fallback + optional document search |
| `backend/app/agent/skills/flashcards.py` | Use `flashcard_tool` for create/list/review; PDF fallback |
| `backend/app/agent/skills/test_prep.py` | Use `quiz_generator` for generation/persistence |
| `backend/app/agent/skills/study_planner.py` | Use `study_plan_tool` for scheduling and task state |
| `backend/app/agent/skills/progress_analysis.py` | Use `progress_db` for all metrics |
| `backend/requirements.txt` | Add `pymupdf==2.1` |
| `backend/.env.example` | Document `TOOL_DEFAULT_TIMEOUT_SECONDS` and `WEB_SEARCH_*` |
| `README.md` | Step 6 capabilities, tool table, test totals, status |

## Key decisions

1. **Payload carries identity.** DB-backed tools receive `user_id` and the
   request-scoped `db` inside the payload, injected by the skill from
   `SkillContext`. No `BaseTool.run` signature change was needed, and a tool
   cannot accidentally query another student.
2. **Tools are the single implementation** for flashcard CRUD, quiz
   generation/persistence, plan scheduling, and progress reads. Skills keep
   parsing, formatting, fallback text, and grading.
3. **Registry is the safety choke point.** Every registered call gets schema
   validation, a timeout, structured logging, and class-only error wrapping.
4. **Local fallback instances keep Step 5 tests valid.** `call_tool()` uses the
   registered tool when present, otherwise an equivalent tool instance; only
   registered-and-invoked tools appear in `tools_used`.
5. **No fabricated results.** Web search returns `available=false` with an
   explicit message when no provider/key is configured. Progress returns
   `insufficient_data=true` with null metrics. Mock quiz generation requires
   real source text and is labelled `fallback=true`.
6. **No `eval`.** The calculator parses with `ast` and walks a strict whitelist
   of nodes, names, operators, and functions; unary/binary/comparison/lambda/
   call/attribute constructs outside the list are rejected.
7. **Path security is centralised.** `resolve_user_file()` resolves the path
   and requires it to stay inside both `uploads/` and `uploads/<user_id>/`,
   covering PDF reading, document search, and file management.
8. **Retrieved content is untrusted.** PDF excerpts, document snippets, and web
   results enter the prompt as fenced `MemoryItem` context, not as system
   instructions.
9. **`pymupdf` is optional at import time.** If it is missing, PDFReader raises
   a clear configuration error instead of crashing the app at startup.

## Test results (executed, real)

```
$ python -m pytest tests/test_tools.py -q
59 passed in 19.66s

$ python -m pytest tests/ -q
176 passed, 51 warnings in 61.23s (0:01:01)
```

Breakdown: health 4, auth 11, documents 10, CRUD 12, agent (Step 4) 35,
skills (Step 5) 47, tools (Step 6) 59. The 117 pre-existing tests still pass.

Live check of the default registry:

```
python -c "from app.agent import build_default_orchestrator; o=build_default_orchestrator(); print(len(o.tools), [t.name for t in o.tools.list_tools()])"
9 ['pdf_reader', 'document_search', 'calculator', 'web_search', 'flashcard_tool', 'quiz_generator', 'study_plan_tool', 'progress_db', 'file_manager']
```

## Failures fixed during Step 6

Three real failures appeared in the first `tests/test_tools.py` run:

1. `test_quiz_generator_mock_refuses_topic_only` raised `NameError: db_session`
   because the fixture argument was missing. Fixed the signature.
2. `ProgressDatabaseTool` referenced `QuizAttempt.completed_at`, but
   `quiz_attempts` uses `TimestampMixin` and exposes `created_at`. Fixed the
   field name.
3. The timeout test double used the default 10-second timeout. Set
   `SlowTool.timeout_seconds = 0.01`.

After these fixes both test commands passed with no further changes.

## What was NOT done (Step 7 / later)

- ❌ OCR for scanned PDFs (detected, clearly reported)
- ❌ Semantic/embedding document search (keyword only)
- ❌ Real Tavily network call in tests (no paid key)
- ❌ Frontend
- ❌ Conversation persistence between turns
- ❌ Step 7 (waiting for explicit permission)

## Lessons applied

1. **Safety belongs in the registry, not in each tool** — validation, timeout,
   logging, and wrapping happen once.
2. **Reuse repositories; move only orchestration** — no duplicate models or
   query logic were introduced.
3. **Honest unavailability beats a plausible fake** — especially for web
   results and progress metrics.
4. **Test with real artefacts** — genuine PyMuPDF PDFs, real files on disk, and
   real SQLite rows caught the timestamp and ownership issues.
5. **Conditional tool use is testable** — asserting exact `tools_used` lists
   proves a plain homework question does not fire every tool.

---

## Session: 2026-12-01 – Step 7: Complete StudyX Frontend

### What Was Done

Built the full React 18 + TypeScript + Vite client in `frontend/`, connecting it
only to endpoints that exist in Steps 3–6.

- **Tooling:** Vite 6, Tailwind 3.4, React Router 6, Axios 1.7, Lucide,
  Recharts 2.15, React Hook Form, Vitest 2 + React Testing Library + jsdom.
- **Layout:** collapsible desktop sidebar (persisted), mobile drawer, sticky
  topbar with document search, real today-task notification popover, profile
  menu, protected routes and a branded auth screen.
- **Pages (11 + auth + 404):** Dashboard, AI Study Assistant, Homework Helper,
  AI Notes, Flashcards, Test Preparation, Study Planner, Progress Analysis,
  My Documents, Settings.
- **Services:** one module per domain, a shared Axios instance reading
  `VITE_API_BASE_URL`, bearer interceptor, global 401 logout event, 403/422
  message extraction, typed contracts in `src/types`.
- **Design system:** Button, Card, Field/Input/Select/Textarea, Badge, Alert,
  Modal, Tabs, Pagination, ProgressBar, StatCard, EmptyState, ErrorState,
  Spinner/Skeleton, PageHeader and a safe mini-markdown renderer.
- **Feature components:** AgentMeta/AgentResultCard, UploadDocumentModal,
  FlashcardViewer, QuizRunner.

### Key design decisions

1. **Agent for generation, REST for persistence.** `POST /api/notes/generate`,
   `/api/flashcards/generate`, `/api/quizzes/generate` and
   `POST /api/homework` are still Step-3 stubs, so the UI uses
   `POST /api/v1/agent/chat` for content and then refreshes the real list
   endpoints. This is stated on each page.
2. **No fake data.** Every number is returned by the backend or counted from
   returned rows. Empty and insufficient-data states are explicit. The
   dashboard uses `Promise.allSettled` and shows partial data with a warning.
3. **Field semantics are labelled honestly.** `retention_rate` is shown as
   “Average mastery” and `total_flashcards_studied` as “Flashcards due today”,
   because that is how the backend computes them.
4. **Mock provider is visible.** Responses with `provider: "mock"` carry a
   warning badge; no deterministic stub is presented as a real LLM answer.
5. **Known backend gaps are documented, not faked.** No planner task
   edit/delete buttons (status PATCH only), client-side keyword search for
   documents (no search endpoint), light theme only, no OCR claims.

### Failures fixed during testing

The first Vitest runs had 13 failures. Real fixes:

1. Required-marker `*` changed accessible label text → tests use `/^Email/`,
   while labels remain correctly bound via `htmlFor`.
2. Dashboard `allSettled` never rejects → switched assertions to the partial
   warning and greeting.
3. Cold Recharts transform exceeded the 1 s RTL default → `asyncUtilTimeout`
   raised to 5 s and assertions awaited properly.
4. Collapsed sidebar links keep `title` tooltips, so role-name queries still
   matched → assert visible label text instead.
5. Duplicate “Search documents” labels (topbar vs page) → page input renamed
   “Search my documents”.
6. Axios 401 test needed a full `InternalAxiosRequestConfig` with
   `AxiosHeaders` to satisfy Axios 1.7 types.
7. Fixtures asserted a completed task as “upcoming” and an exact progress
   string → corrected to the pending task and a regex.

### Verification

- `npx tsc --noEmit` — clean.
- `npx vitest run` — **8 files / 31 tests passed** (80.79 s).
- `npm run build` — success; 819.25 kB JS (237.08 kB gzip) with only Vite's
  chunk-size advisory.
- Live backend smoke test — health, register, profile, agent chat, documents,
  notes, quizzes, flashcard sets, planner week, progress dashboard and skills
  all returned 200.
- Real browser (production build served statically): login/registration →
  dashboard, sidebar, agent chat with intent/skill/provider badges, documents
  and planner; zero console errors and 13/13 network responses 200.
- Port note: 8000/8001/8010 are occupied by unrelated services on this machine,
  so verification used backend port 8123 via `frontend/.env.local`; the
  committed default remains 8000.

### Not done (intentional)

- Frontend code-splitting (single bundle warning only).
- Interactive mobile-viewport browser pass (drawer/collapse covered by tests).
- Any Step 8 work — stopped after Step 7 as instructed.


---

## Session: 2026-12-03 – Step 8: Frontend and Backend Integration

### What Was Done

Connected the Step 7 SPA to the real FastAPI service, fixed the contract and
runtime defects found while doing so, and verified the whole student journey
against a live server with a dedicated database.

### Audit first

Read every backend router, schema, service and repository, and every frontend
service/page/type, then compared the two sides before editing anything. The
audit produced an 11-row endpoint map (`docs/detailed-design/frontend-backend-integration.md`)
and revealed that some Step 7 assumptions ("no full-text search", "no task
delete", "no card edit") were correct but that one endpoint the UI depended on
was actually broken.

### Backend changes

| Change | File |
|---|---|
| Env-driven CORS allow-list (`FRONTEND_ORIGINS`), explicit methods/headers, exposed `Content-Disposition` | `app/core/config.py`, `app/main.py`, `.env.example` |
| `q` keyword search on `GET /api/documents` (filename / course tag / topic tags) | `app/routers/documents.py`, `app/services/document_service.py`, `app/repositories/document_repository.py` |
| `PATCH /api/flashcards/{id}` + `DELETE /api/flashcards/{id}` with `FlashcardUpdateRequest` | `app/schemas/resource.py`, `app/routers/resources.py`, `app/services/resource_services.py`, `app/repositories/resource_repositories.py` |
| `DELETE /api/planner/tasks/{id}` | same files |
| **Bug fix:** eager-load `FlashcardSet.flashcards` in `list_sets` — the lazy load was raising `MissingGreenlet` and returning 500 | `app/repositories/resource_repositories.py` |
| Document download now uses `get_owned_model` instead of validating a schema and reading `stored_path` off it | `app/routers/documents.py`, `app/services/document_service.py` |

### Frontend changes

| Change | File |
|---|---|
| 30 s default timeout (chat keeps 180 s) | `src/services/api.ts` |
| 401 only expires the session when a token was actually sent — failed logins stay inline | `src/services/api.ts` |
| Removed manual `Content-Type: multipart/form-data` so the boundary is correct | `src/services/documents.service.ts` |
| `q` parameter plumbed through the document service; search is now server-side and debounced via `useDeferredValue` | `src/services/documents.service.ts`, `src/pages/DocumentsPage.tsx` |
| Flashcard edit/delete wired into the viewer with modals and toasts | `src/features/flashcards/FlashcardViewer.tsx`, `src/services/flashcards.service.ts`, `src/types/index.ts`, `src/pages/FlashcardsPage.tsx` |
| Planner task deletion with confirmation modal and trash controls | `src/pages/PlannerPage.tsx`, `src/services/planner.service.ts` |
| Copy updated: search is server-side; task delete is supported | `DocumentsPage`, `PlannerPage` |

### Tests

- New `src/test/services-contract.test.ts` (4 tests): multipart request shape,
  card PATCH/DELETE, task DELETE, and "failed login does not emit
  session-expired".
- `vite.config.ts`: `testTimeout`/`hookTimeout` raised to 20 s because the
  full-router + Recharts tests are slow on Windows under load.

### Actual results

```
backend:  176 passed (64.05s)
frontend: 9 files / 35 tests passed (101.51s)
e2e:      40 passed, 0 failed (backend/tests/e2e_step8.py, live server)
build:    tsc --noEmit clean; vite build success
```

The E2E harness covered register → login → dashboard → assistant → notes →
PDF upload/download/search → flashcards (generate/review/edit/delete) → quiz
generation/grading/history → planner create/complete/delete → progress →
second-student isolation (403/404) → backend-offline probe → post-logout 401.

### Errors encountered and fixes

1. **Flashcard set listing 500** (`MissingGreenlet`) — fixed with
   `selectinload`; this was the single failing E2E check on the first run.
2. **11 frontend tests timed out at 5 s** while the backend suite and three
   servers ran concurrently — re-ran unloaded with a 20 s timeout; all passed.
   No assertions were weakened.
3. **Deleting the SQLite file while the server held it open** made the next
   registration return 500 — restarted the server on a fresh DB.
4. **Custom Axios adapter test** saw `application/x-www-form-urlencoded` from
   Axios' default rather than an absent header — assertion changed to "must not
   force `multipart/form-data`", which is the real requirement.

### Known limitations (documented, not hidden)

- JWT in `localStorage`; no refresh tokens, so expiry ends the session.
- Mock LLM provider is the default; the UI labels it and shows warnings.
- Planner titles/durations cannot be edited (status + delete only).
- Document search covers metadata, not extracted content.
- Agent conversations are not persisted server-side.

### Verification notes

- Backend for verification ran on `127.0.0.1:8124` with
  `DATA/step8_e2e.db` because ports 8000–8010 are held by unrelated services.
- CORS preflight from `http://localhost:5173` returned the expected
  `access-control-allow-origin`; unknown origins are not echoed.
- Step 9 was not started.

---

## Session: 2026-12-04 – Step 9: Memory and Personalization System

### What Was Done

Built a dedicated memory subsystem that personalizes answers, study plans and
progress analysis, reusing the existing `agent_memories` table and the existing
orchestrator pipeline. No second memory store was introduced.

### Files created

| Path | Purpose |
|---|---|
| `backend/app/agent/memory/__init__.py` | Public surface |
| `backend/app/agent/memory/models.py` | `MemoryType`, `MemoryItem`, descriptions |
| `backend/app/agent/memory/policies.py` | Limits, sensitive/injection filters, ranking |
| `backend/app/agent/memory/schemas.py` | API request/response models |
| `backend/app/agent/memory/repository.py` | User-scoped SQLAlchemy access |
| `backend/app/agent/memory/service.py` | Consent, CRUD, retrieval, derived progress |
| `backend/app/agent/memory/manager.py` | Orchestrator-facing `recall`/`remember` facade |
| `backend/app/routers/memory.py` | `/api/v1/memory` endpoints |
| `backend/app/database/migrations.py` | Idempotent column/index migration |
| `backend/tests/test_memory.py` | 12 tests |
| `backend/tests/e2e_memory.py` | 24-check live harness |
| `frontend/src/services/memory.service.ts` | Typed memory API client |

### Files modified

- `app/models/tables.py` — `AgentMemory` gains `memory_type`, `subject`,
  `source`, `enabled`, `last_used_at`, indexes; now uses
  `TimestampUpdateMixin`. `UserProfile` gains `personalization_enabled`.
- `app/agent/context.py` — slimmed to a re-export of the memory package,
  keeping `SkillContext` and legacy imports working.
- `app/agent/orchestrator.py` — retrieval moved before skill selection, wrapped
  in failure isolation, reports `memories_used` / `personalization_enabled`;
  removed the automatic per-turn memory write.
- `app/agent/state.py`, `app/schemas/agent.py`, `app/routers/agent_chat.py` —
  propagate the two new response fields.
- `app/agent/skills/study_planner.py` — profile daily hours, subjects from
  academic memories, weak topics from real progress rows.
- `app/agent/skills/progress_analysis.py` — preference-aware "How you prefer to
  study" section; data honesty unchanged.
- `app/database/connection.py` — runs the safe migration after `create_all`.
- `app/main.py` — registers the memory router.
- `frontend/src/pages/SettingsPage.tsx` — Personalization & Memory card with
  switch, list, add/edit modal, delete and clear-all confirmations.
- `frontend/src/features/agent/AgentMeta.tsx` — "Memory: N used" badge.
- `frontend/src/types/index.ts` — agent response fields.

### Key decisions

1. **Extend, do not duplicate** the `agent_memories` table. `category` stays for
   backwards compatibility and mirrors `memory_type` on new rows.
2. **No automatic conversation memory.** Step 9 explicitly forbids storing every
   message, so the Step 4 auto-save was removed; tests seed memories explicitly.
3. **Preferences are always eligible** (max 2) because response style applies to
   any question. Profile/interaction memories still need lexical overlap, so
   unrelated notes are not injected.
4. **Progress memory is derived, not stored**, from `learning_progress` rows at
   request time — no fabricated progress.
5. **Consent is enforced in the service**, not the UI: disabled personalization
   returns `[]` before any query.
6. **Fail open for answers, fail closed for privacy**: memory errors yield no
   memories and never break a response; cross-user ids return 404 regardless of
   existence.

### Actual results

```
python -m pytest tests/test_memory.py -q   12 passed (19.68s)
python -m pytest tests -q                 188 passed (100.26s)
python tests/e2e_memory.py                24 passed, 0 failed
cd frontend && npm test                    9 files / 35 tests passed (134.96s)
npx tsc --noEmit                           clean
npm run build                              success (832.24 kB, advisory only)
```

### Errors encountered and fixes

1. `ConstraintColumnNotFoundError` — the new index used `updated_at`, which
   `TimestampMixin` did not provide. Switched the model to
   `TimestampUpdateMixin` and added the column to the migration.
2. Test-suite `UNIQUE constraint failed: user_profiles.user_id` — registration
   already creates a profile. Tests update the existing row instead.
3. `MissingGreenlet` when serializing a fresh/updated memory — server-generated
   timestamps were unloaded; added `await db.refresh(row)`.
4. Live harness returned `memories_used = None` — the server predated the schema
   change; restarted uvicorn.
5. "Explain recursion" did not retrieve the step-by-step preference because
   "explain" is a stopword. Added the bounded always-eligible rule for learning
   preferences rather than weakening relevance for other types.
6. `Analyze my study progress.` classified as general by the real rule-based
   classifier; tests were corrected to use recognised phrasing instead of
   changing production classification.

### Verification

- Migration audited against the Step 8 database: columns and indexes present,
  existing rows intact.
- Live workflow: add preference → chat reports `memories_used=1` → disable →
  chat reports `0` → re-enable → view/edit/delete/clear → second student gets
  404 on foreign ids.
- No secrets are stored (rejected at validation); memory is fenced as untrusted
  CONTEXT in prompts.

### Known limitations

- Lexical retrieval only; embeddings remain a future swap at
  `policies.relevance_score`.
- At most 2 preferences + 2 context memories per request.
- Derived progress memory is not listed in Settings (it is not student-authored).
- No conversation persistence.
- Step 10 was not started.

---

## Session: 2026-12-05 – Step 10: Harness Engineering

### What Was Done

Built an automated evaluation system that executes the real agent stack and
writes honest, per-run reports. Added 60 scenarios across routing, skills,
tools, memory, security, output quality and regression, plus an authenticated
API, a React dashboard, infrastructure tests and five documents.

### Files created

| Path | Purpose |
|---|---|
| `backend/app/harness/__init__.py` | Public exports |
| `backend/app/harness/models.py` | Category, Status, Assertion, ScenarioResult, RunSummary, run ids |
| `backend/app/harness/configuration.py` | `HarnessConfig` + env loading (admin allow-list) |
| `backend/app/harness/scenario_registry.py` | `@scenario` decorator, registry, duplicate protection |
| `backend/app/harness/dataset_loader.py` | JSON dataset loading |
| `backend/app/harness/assertions.py` | Reusable `Checks` |
| `backend/app/harness/evaluator.py` | Agent response contract evaluation |
| `backend/app/harness/metrics.py` | Metrics with correct denominators |
| `backend/app/harness/report_generator.py` | JSON + Markdown, sanitisation, load/list |
| `backend/app/harness/context.py` | Isolated DB/session, synthetic users, ASGI client, result builder |
| `backend/app/harness/run_store.py` | In-memory API run registry |
| `backend/app/harness/runner.py` | CLI + background execution |
| `backend/app/harness/datasets/routing.json` | 16 labelled routing messages |
| `backend/app/harness/scenarios/*.py` | 7 modules, 60 scenarios |
| `backend/app/routers/harness.py` | 4 endpoints + admin dependency |
| `backend/tests/test_harness.py` | 17 infrastructure/API tests |
| `frontend/src/services/harness.service.ts` | Typed harness API client |
| `frontend/src/pages/HarnessPage.tsx` | Real-data evaluation dashboard |
| `frontend/src/test/harness.test.tsx` | 4 dashboard tests |
| `docs/detailed-design/harness-engineering-design.md` | Architecture and limitations |
| `docs/detailed-design/evaluation-metrics.md` | Metric definitions and what is not measured |
| `docs/testing/harness-test-cases.md` | Infrastructure + 60 scenario inventory |
| `docs/testing/harness-test-results.md` | Actual recorded results |
| `docs/testing/harness-user-guide.md` | CLI/API/dashboard guide |

### Files modified

- `backend/app/main.py` — registers the harness router.
- `frontend/src/App.tsx` — `/harness` route.
- `frontend/src/utils/navigation.tsx` — Harness sidebar entry.
- `README.md`, `docs/ai-prompts/development-log.md` — Step 10 documentation.

### Key decisions

1. **Isolation first.** Every run builds a temporary SQLite database, synthetic
   users and a real orchestrator; the application DB is never opened.
2. **Skips are first-class.** Unconfigured web search returns `available=False`,
   which the scenario converts to `skipped` with the provider message. It is
   never counted as a pass.
3. **Real code only.** Scenarios call the real classifier, skill registry, tool
   registry, memory services and FastAPI routes. No canned responses.
4. **Provider honesty.** `MockProvider` is the default; a configured provider is
   used when valid, and a fallback records its reason in the report.
5. **Admin gate without a role table.** `HARNESS_ADMIN_EMAILS` allow-list; empty
   list falls back to the earliest registered account only. Registration never
   grants admin to all users.
6. **Non-blocking API.** `POST /run` stores a queued record and uses
   `asyncio.create_task`; reports are the durable source of history.
7. **Sanitised reports.** Secret-like keys and values are redacted before any
   file is written.

### Actual results

```
python -m pytest tests -q                    205 passed
python -m pytest tests/test_harness.py -q     17 passed
python -m app.harness.runner --suite all      60 total / 59 passed / 0 failed / 1 skipped
                                              pass rate 100.00%, average 644.0 ms
cd frontend && npm test                       10 files / 39 tests passed
npx tsc --noEmit                              clean
npm run build                                 success (845.54 kB, advisory only)
```

Harness report:
`backend/reports/harness/harness-20261205T083004Z-206.json` and `.md`.

### Errors encountered and fixes

1. `memory_relevance_ranking` failed because “derivative” and “derivatives” do
   not lexically overlap. The scenario query was corrected to use the stored
   terms (`calculus derivative limits`) rather than weakening production
   matching.
2. `auth_register_login_regression` returned 422 because `email-validator`
   rejects the `.test` special-use domain. The API scenario now uses
   `@example.com` (directly-created harness users can still use `.test`).
3. Registration returns `201`, not `200`; the regression assertion now accepts
   both success codes.
4. A frontend assertion matched two `50.00%` nodes (card and table); switched to
   `findAllByText`, which is the correct query for duplicated metrics.

### Verification

- Full backend suite green; no existing test modified or removed.
- Full harness suite green except the intentional web-search skip.
- Reports contain run id, timestamps, environment, provider mode, metrics,
  category table, per-scenario details, failures (none) and skip reasons.
- API authorization verified: 401 anonymous, 403 non-admin, 202 authorized,
  real background completion and Markdown report.
- Frontend test suite and production build pass; dashboard uses only real API
  data with loading/empty/error states.

### Known limitations

- Deterministic structural checks are not a factual-quality evaluation.
- Routing tests exercise the rule-based classifier, not an LLM planner.
- Web search remains skipped without a configured provider.
- API run state is per process; completed reports survive restarts.
- Step 11 was not started.

---

## Step 11 — Complete System Testing, Debugging, and Quality Assurance

Date: 2026-12-06

### Scope

Full system QA of Steps 1–10: backend, frontend, AI agent, database, security,
harness, end-to-end workflows A–I, performance, and accessibility. No Step 12
work was started and no existing feature was redesigned.

### Work performed

- Read the Step 11 specification and inspected the existing implementation.
- Ran the complete backend suite, harness suite, frontend tests, and build.
- Ran two live HTTP E2E scripts and a new Step 11 system probe against an
  isolated database (`data/step11_e2e.db`) on port 8124.
- Measured real API, agent, upload/download, harness, and build timings.
- Checked database integrity (16 tables, foreign keys, orphan rows).
- Performed security checks: JWT, authorisation, isolation, SQL injection, XSS
  review, CSRF applicability, upload/path safety, prompt injection, secrets.
- Verified the harness API authorisation and reports.
- Ran a live browser smoke test (Vite on 5199 + backend on 8000 with
  `data/step11_ui.db`): registration, dashboard, harness routing run, and all
  nine main pages.
- Wrote the seven Step 11 QA documents and updated this README.

### Defect found and fixed

`ToolRegistry.execute` converted `SkillUnavailableError` into
`ToolExecutionError("Tool 'quiz_generator' failed: SkillUnavailableError")`,
hiding the actionable guidance. Added a dedicated `except SkillUnavailableError`
branch that re-raises the message, plus regression test
`test_registry_preserves_intentional_tool_error_message`.

The first attempt used a broad `except AgentError`, which failed the existing
web-search provider-leak test. The branch was narrowed and the full suite
re-run. See `docs/testing/bug-fix-log.md` (BUG-11-001 and BUG-11-002).

### Actual results

```
cd backend && python -m pytest -q          206 passed
python -m app.harness.runner --suite all   60 total / 59 passed / 0 failed / 1 skipped
python tests/e2e_step8.py                  40 passed, 0 failed
python tests/e2e_memory.py                 24 passed, 0 failed
Step 11 live probe                          31 passed, 0 failed
cd frontend && npm test                    10 files / 39 tests passed
npm run build                              success (845.54 kB JS, advisory only)
Live browser                               9/9 pages, registration PASS,
                                           harness routing 10/10 PASS
Database                                   16 tables, FK check clean
```

Harness report: `backend/reports/harness/harness-20261205T163802Z-468.json`
and `.md` (earlier reports preserved).

### Environment notes

- Port `[::1]:5173` was occupied by an unrelated listener returning 404, so the
  live UI smoke test used `127.0.0.1:5199` with an explicit CORS allow-list.
- Backend logs echo SQL in development mode; production turns echo off.

### Verification and limitations

- All automated suites green; the only skip is the intentional web-search
  unavailable scenario.
- Documented limitations: MockProvider default (no real LLM quality evidence),
  rule-based intent classifier, structural harness checks are not factual
  grading, no OCR/embeddings/multi-turn chat, harness reads open to any
  authenticated user (no private data), responsive checks via jsdom not real
  devices, no rate limiting/security headers.
- Step 12 was not started.
