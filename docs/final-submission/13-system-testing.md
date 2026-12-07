# 13. System Testing

## 13.1 Purpose and Scope

This document consolidates the system-level verification of StudyX. It records the test strategy, the commands executed, the observed results, the end-to-end workflows exercised, the defects found and fixed, and the areas that were not tested. All figures are taken from the Step 11 test run of 2026-12-06; no result is estimated or inferred. The scope covers the FastAPI backend, the React single-page client, the AI agent layer (orchestrator, six skills, nine tools, memory), the harness evaluation system, database integrity, and the HTTP surface used by the browser.

## 13.2 Test Strategy by Level

Testing was organised in layers so that a failure could be attributed to the smallest responsible component before higher-level checks were attempted.

| Level | What it verifies | Tooling | Location |
|---|---|---|---|
| Static analysis | Type correctness of the client; import health of the server | `tsc --noEmit`; Python imports | `frontend/`, `backend/` |
| Unit tests | Services, validators, tools, skills, registries, memory policies | pytest | `backend/tests/` |
| API integration | Routers, authentication dependencies, error envelopes, persistence | pytest with HTTPX ASGI transport | `backend/tests/` |
| Live HTTP end-to-end | Real server, sockets, database, full student journey | Standalone scripts | `backend/tests/e2e_step8.py`, `e2e_memory.py` |
| Harness evaluation | Routing, skills, tools, memory, security, output, regression | Harness runner | `backend/app/harness/` |
| Frontend component/integration | Pages, forms, state, error handling, navigation | Vitest + React Testing Library | `frontend/` |
| Browser smoke test | Real rendering, real login, real harness run | Manual browser session | Documented in Step 11 |
| Database integrity | Schema presence, foreign keys, orphan rows | SQLite PRAGMA queries | `data/` |

Unit and API tests isolate the application with a temporary database. The live end-to-end scripts start an actual Uvicorn process and exercise it over HTTP, which is the level at which CORS, serialisation, and authentication headers are genuinely tested. The harness runs in its own temporary database so that no student record is read or modified.

## 13.3 Commands Executed

```bash
# Backend unit and API tests
cd backend
python -m pytest -q

# Harness evaluation
python -m app.harness.runner --suite all
python -m app.harness.runner --category security
python -m app.harness.runner --scenario calculator_safe_expression

# Live HTTP end-to-end (requires a running backend)
python tests/e2e_step8.py
python tests/e2e_memory.py

# Frontend
cd frontend
npm test -- --run
npm run build
```

## 13.4 Overall Results

| Area | Result |
|---|---|
| Backend automated tests | 206 passed, 0 failed |
| Backend live HTTP end-to-end | 40 / 40 checks passed |
| Memory live HTTP end-to-end | 24 / 24 checks passed |
| Step 11 system QA probe | 31 / 31 checks passed |
| Harness full suite | 60 scenarios: 59 passed, 0 failed, 1 skipped |
| Frontend component tests | 10 files / 39 tests passed |
| Frontend production build | Success in 36.63 s |
| Live browser smoke test | Registration and harness run passed; 9 / 9 pages rendered |
| Database integrity | 16 tables, no foreign-key violations, no orphans |

Backend suite duration was 85.90 s. Frontend suite duration was 187.28 s. The build produced 845.54 kB of JavaScript (243.78 kB gzip) and 37.92 kB of CSS (7.26 kB gzip); Vite emitted a chunk-size advisory, which is a warning rather than an error.

## 13.5 Backend Suite Breakdown

| Suite | Tests | Focus |
|---|---:|---|
| `test_health.py` | 4 | Health endpoint and application boot |
| `test_auth.py` | 11 | Registration, login, token validation, duplicates |
| `test_documents.py` | 10 | Upload, download, limits, ownership |
| `test_crud.py` | 12 | Notes, flashcards, quizzes, planner, progress |
| `test_agent.py` | 35 | Orchestrator, classifier, provider, validation |
| `test_skills.py` | 47 | Six skills and their parameters |
| `test_tools.py` | 60 | Nine tools, registry, timeouts, error wrapping |
| `test_memory.py` | 12 | Memory policy, retrieval, consent, isolation |
| `test_harness.py` | 17 | Scenario selection, authorisation, reporting |
| **Total** | **206 passed** | |

The `test_tools.py` count includes one regression test added during Step 11 for the defect described in section 13.11.

## 13.6 Frontend Results

The Vitest suite comprises ten files and thirty-nine tests. It covers the application shell (unauthenticated redirect, session restore, sidebar navigation to every page, mobile drawer, desktop collapse, 404), login and registration validation, dashboard statistics and partial-failure states, the assistant message flow and retry, document upload validation, flashcard review, quiz answering and history, harness metrics and run flow, API error extraction, and service contract paths. The production build ran `tsc --noEmit` followed by `vite build`, transformed 2,105 modules, and succeeded. The only notice was Vite's advisory that the main chunk exceeds 500 kB.

## 13.7 Live HTTP End-to-End

The Step 8 script exercises the complete student journey against a live backend: health, CORS preflight, registration, login, profile retrieval, wrong password, missing and expired tokens, an empty dashboard, agent chat, note generation and update, PDF upload, authenticated download, search and filtering, unsupported and oversized uploads, flashcard generation and review, quiz generation and grading, planner creation and completion, progress aggregates, second-student isolation, a backend-unavailable probe, and post-logout rejection. Result: 40 of 40 checks passed.

The memory script exercises personalization defaults, memory creation, retrieval during a relevant request, disabled personalization, listing, editing, duplicate rejection, secret-like and instruction-override rejection, cross-user isolation, deletion, clear confirmation, and authentication requirement. Result: 24 of 24 checks passed.

The Step 11 probe adds authentication rejection, the public skill catalogue, empty-message validation, SQL-injection login and search, all nine intents, a 1.85 MB upload/download/search/delete cycle, harness authorisation, report download, and a secret scan. Result: 31 of 31 checks passed.

## 13.8 Agent Behaviour and Harness Results

Intent routing was correct for all nine intents plus one ambiguous input (10 / 10). Three requests returned `success=false` by design: with the deterministic MockProvider, note, flashcard, and quiz generation require pasted material, and the skills return an actionable message instead of fabricating content.

The final harness run (`harness-20261205T163802Z-468`) used the mock provider and produced:

```
Total: 60  Passed: 59  Failed: 0  Skipped: 1
Pass rate (passed / executed): 100.00%
Average duration: 306.1 ms
```

Category counts were routing 10, skills 8, tools 11, memory 7, security 12, output 6, and regression 6. The single skip is `web_search_reports_unavailable`, because no search provider is configured; it is excluded from the pass-rate denominator rather than counted as a pass.

## 13.9 Database Integrity

Read-only checks after the end-to-end runs confirmed 16 tables: `agent_execution_logs`, `agent_memories`, `document_chunks`, `flashcard_sets`, `flashcards`, `homework_sessions`, `learning_progress`, `notes`, `quiz_attempts`, `quiz_questions`, `quizzes`, `study_documents`, `study_plans`, `study_tasks`, `user_profiles`, and `users`. `PRAGMA foreign_key_check` reported no violations, and orphan checks returned zero for document chunks, flashcards, quiz questions, study tasks, and memories. Every user had a matching profile.

## 13.10 End-to-End Workflow Verification (A–I)

| Workflow | Result | Evidence |
|---|---|---|
| A. Registration, login, dashboard, profile | PASS | Live browser registration; E2E profile check |
| B. Homework assistance | PASS | Intent probe selected `homework_helper`; session persisted |
| C. AI notes generate, save, reopen, update | PASS | E2E generation and update |
| D. Flashcards create, review, delete | PASS | E2E spaced-repetition transition 1 → 2; delete verified |
| E. Test preparation generate, answer, score | PASS | E2E score 66.67%; attempt history |
| F. Study planning create, complete, delete | PASS | E2E 14 tasks; status update; delete |
| G. Memory and personalization | PASS | E2E `memories_used` 1 → 0; isolation enforced |
| H. Document upload, search, delete | PASS | E2E PDF; QA 1.85 MB text; 404 after delete |
| I. Harness run, report, authorisation | PASS | Browser run 10/10; API 202/403; report 200 |

## 13.11 Defects Found and Fixed

### BUG-11-001 — Actionable error replaced by a class name

A topic-only quiz request under the MockProvider returned `Tool 'quiz_generator' failed: SkillUnavailableError` instead of the guidance written by the tool. The tool registry caught every unexpected exception and reduced it to the class name. Because `SkillUnavailableError` carries a message intended for the student, the fix added a dedicated branch that re-raises it unchanged, while the generic branch continues to mask unexpected internal text. A regression test, `test_registry_preserves_intentional_tool_error_message`, asserts that the message is preserved and the class name is absent.

### BUG-11-002 — Regression introduced by the first fix attempt

The first attempt passed every `AgentError` through unchanged. The full suite then failed on `test_web_search_provider_error_is_wrapped_without_leaking_details`, because provider error text could reach the student. The branch was narrowed to `SkillUnavailableError` only. The targeted run passed, and the full suite was re-run to 206 passed. No assertion was weakened or removed.

## 13.12 Evidence Logs

| Log | Content |
|---|---|
| `backend/reports/pytest_step11.log` | First full backend run |
| `backend/reports/pytest_step11_final.log` | Final backend run (206 passed) |
| `backend/reports/e2e_step8_step11.log` | 40-check HTTP end-to-end |
| `backend/reports/e2e_memory_step11.log` | 24-check memory end-to-end |
| `backend/reports/system_qa_step11.log` | 31-check Step 11 probe |
| `backend/reports/intent_skill_map_step11.log` | Intent-to-skill matrix |
| `backend/reports/negative_paths_step11_after_fix.log` | Actionable failure messages |
| `backend/reports/db_integrity_step11.log` | Table and orphan checks |
| `backend/reports/performance_step11.log` | Timed HTTP measurements |
| `backend/reports/harness_step11_final.log` | Final harness CLI output |
| `frontend/test_step11.log` | Vitest output |
| `frontend/build_step11.log` | TypeScript and Vite build output |

## 13.13 What Was Not Tested

- Real large-language-model output quality, because no provider key is configured; the default provider is deterministic.
- Concurrent users and throughput; no load generator was used.
- Physical mobile and tablet devices; responsive behaviour was verified through component tests and CSS review.
- Browser end-to-end submission of the homework, notes, quiz, and planner forms. These were covered by API end-to-end checks and component tests; the browser session confirmed that the pages render without errors.
- Scanned or image-only PDFs, which are detected and reported but not OCR-processed.
- Semantic document and memory search, which is keyword-based in the current implementation.
- Factual accuracy of generated study material, which the harness does not judge.
