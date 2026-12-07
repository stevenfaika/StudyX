# StudyX System Test Plan (Step 11)

Version: 1.0
Date: 2026-12-06 (Asia/Shanghai)
Project: StudyX – AI-Powered Study Partner
Repository: `D:\Trae\StudyX`

## 1. Purpose

This plan defines the complete system-level verification performed in Step 11:
backend quality assurance, frontend quality assurance, AI agent quality
assurance, database integrity, security, harness verification, end-to-end user
workflows, performance measurement, accessibility, and regression testing.

The goal is to establish what actually works, fix reproducible defects, and
record honest limitations. No test result in this document is fabricated, and
no test was weakened to obtain a passing result.

## 2. Scope

### In scope

- FastAPI backend: startup, database initialisation, authentication, input
  validation, error handling, uploads/downloads, all registered routes, and
  per-user data isolation.
- React frontend: startup, build, routing, authentication guards, all main
  pages, forms, loading/error/empty states, responsive behaviour covered by
  component tests, and live browser smoke testing.
- AI agent: rule-based intent classification for all 9 intents, skill
  selection and execution for 6 skills, the 9 tools, memory integration,
  response validation, execution logging, and honest provider reporting.
- Database: 16 tables, foreign keys, create/read/update/delete lifecycles,
  duplicate handling, and orphan checks.
- Security: JWT handling, authorisation, user isolation, SQL injection, XSS
  risk, CSRF exposure, upload validation, path traversal, prompt injection,
  secret exposure, and harness authorisation.
- Harness (Step 10): scenario registration/execution, metric denominators,
  JSON/Markdown report generation, report preservation, redaction, API
  restriction, and dashboard display.
- End-to-end workflows A–I from the Step 11 specification.
- Performance and responsiveness measurements on the real application.
- Accessibility and usability checks that can be verified deterministically.

### Out of scope

- Real LLM quality evaluation (no LLM API key is configured; MockProvider is
  the default). The harness verifies structure, routing, persistence and
  security — not factual accuracy.
- OCR of scanned PDFs, vector embeddings for semantic search, and multi-turn
  conversational memory.
- Load testing at production scale.
- Penetration testing with specialised offensive tooling.
- Real mobile-device testing (responsive layout is exercised through jsdom
  component tests and desktop live-browser checks).

## 3. Test environment

| Item | Value |
|---|---|
| OS | Windows 11 (PowerShell 5.1) |
| Python | 3.13.12 |
| Node.js | v22.14.0, npm 10.x |
| Backend framework | FastAPI + SQLAlchemy 2 (async) + aiosqlite |
| Database | SQLite file database |
| Frontend | React 18, TypeScript, Vite 6.0.7, Tailwind CSS |
| Test frameworks | pytest + pytest-asyncio (backend), Vitest + React Testing Library (frontend) |
| LLM provider | MockProvider (deterministic); `LLM_PROVIDER=mock` |
| Web search provider | Not configured — expected to report unavailable |
| Backend QA port | `http://127.0.0.1:8124` with `data/step11_e2e.db` |
| Live UI backend | `http://127.0.0.1:8000` with `data/step11_ui.db` |
| Live UI frontend | `http://127.0.0.1:5199` (Vite dev server) |

Isolated databases are used for every live run. The developer database
`data/studyx.db` is not used for destructive tests.

## 4. Test levels and strategy

| Level | Method |
|---|---|
| Unit | `pytest` suites for auth, documents, CRUD, agent, skills, tools, memory, harness |
| Integration | Live HTTP end-to-end scripts (`tests/e2e_step8.py`, `tests/e2e_memory.py`) against a dedicated database |
| System | Step 11 QA probe: intents, authz, injection inputs, uploads, harness API |
| Frontend component | Vitest + React Testing Library, including full router render and mobile drawer |
| Build verification | `tsc --noEmit && vite build` |
| Live UI | Browser automation against the real Vite + FastAPI stack |
| Non-functional | Timed HTTP probes, database integrity queries, harness metrics |

## 5. Entry criteria

- Steps 1–10 implemented and previously verified.
- Backend and frontend dependencies installed.
- No pending schema migrations.
- Test databases can be created without touching user data.

## 6. Exit criteria

- All automated suites executed and results recorded.
- Every failed check either fixed with a regression test, or documented as an
  accepted limitation with a reason.
- Harness full suite produces a report with accurate denominators.
- No secrets or private user data appear in reports or logs reviewed here.
- The seven Step 11 documents completed and the README updated.

## 7. Test data

- Live tests register unique timestamped accounts (e.g.
  `qa.<timestamp>@example.com`) with the password `secret123` in isolated
  databases.
- Uploaded fixtures are generated locally: small PDFs via PyMuPDF and a
  ~1.85 MB plain-text document for upload/download timing.
- No production or personal user records are modified or deleted.

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Ports occupied on the developer machine | Use 8124/8000/5199 with explicit checks; never reuse an unknown listener |
| Stale server running old code | Restart uvicorn after code changes; verify health endpoint and behaviour |
| MockProvider mistaken for a real LLM | Every response and report records `provider=mock`; docs state the limitation |
| Flaky timing measurements | Record min/median/mean/max over repeated requests; describe the machine |
| UI smoke test blocked by environment | Fall back to component tests plus live browser checks on a free port |

## 9. Roles

Single developer/QA engineer (the project author) executing all levels, with
automation performing the assertions.

## 10. Artifacts produced

- `docs/testing/system-test-cases.md`
- `docs/testing/system-test-results.md`
- `docs/testing/bug-fix-log.md`
- `docs/testing/security-test-report.md`
- `docs/testing/performance-test-report.md`
- `docs/testing/final-quality-assurance-report.md`
- Raw evidence logs under `backend/reports/` (`pytest_step11*.log`,
  `e2e_step8_step11.log`, `e2e_memory_step11.log`, `system_qa_step11.log`,
  `intent_skill_map_step11.log`, `negative_paths_step11*.log`,
  `db_integrity_step11*.log`, `performance_step11.log`,
  `harness_step11*.log`) and harness reports under
  `backend/reports/harness/`.
