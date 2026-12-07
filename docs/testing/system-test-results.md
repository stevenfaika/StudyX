# StudyX System Test Results (Step 11)

Date: 2026-12-06 (Asia/Shanghai)
Test cases: [system-test-cases.md](system-test-cases.md)
Plan: [system-test-plan.md](system-test-plan.md)

All numbers below come from commands executed on this machine. Raw logs are
listed in section 9.

## 1. Executive summary

| Area | Result |
|---|---|
| Backend automated tests | **206 passed, 0 failed** |
| Backend live HTTP E2E (Step 8 script) | **40 / 40 checks passed** |
| Backend live memory E2E (Step 9 script) | **24 / 24 checks passed** |
| Step 11 system QA probe | **31 / 31 checks passed** |
| Intent routing (9 intents + 1 ambiguous) | **10 / 10 correct** |
| Harness full suite | **60 scenarios: 59 passed, 0 failed, 1 skipped** |
| Frontend component tests | **10 files / 39 tests passed** |
| Frontend production build | **Success** (`tsc --noEmit` + `vite build`) |
| Live browser smoke test | **9 / 9 pages rendered; registration + harness run passed** |
| Database integrity | **16 tables, no FK violations, no orphans** |
| Defects found and fixed | **1** (tool error message leak) |
| Remaining defects | **0 known functional defects** |
| Accepted limitations | 9 (see final QA report) |

## 2. Backend automated tests

Command:

```bash
cd backend
python -m pytest -q
```

Final result:

```
1 failed, 205 passed  ← first run after the initial fix attempt
206 passed           ← final run after narrowing the fix
```

Breakdown:

| Suite | Tests |
|---|---|
| `test_health.py` | 4 |
| `test_auth.py` | 11 |
| `test_documents.py` | 10 |
| `test_crud.py` | 12 |
| `test_agent.py` | 35 |
| `test_skills.py` | 47 |
| `test_tools.py` | 60 (59 + 1 Step 11 regression test) |
| `test_memory.py` | 12 |
| `test_harness.py` | 17 |
| **Total** | **206 passed** |

The first run after the initial fix exposed a genuine regression: the
web-search provider error test failed because the new `except AgentError`
branch forwarded internal provider text. The fix was narrowed to
`SkillUnavailableError` only, and the full suite then passed. This is recorded
as BUG-11-002 in [bug-fix-log.md](bug-fix-log.md).

## 3. Live backend end-to-end (real HTTP)

### 3.1 Step 8 integration script

Environment: backend at `http://127.0.0.1:8124`, database
`data/step11_e2e.db`, provider `mock`.

```bash
python tests/e2e_step8.py
```

```
SUMMARY: 40 passed, 0 failed, 40 checks
```

Covered: health, CORS preflight, registration/login, `/api/users/me`, wrong
password, missing/expired token, empty dashboard, agent chat, notes generation
and update, PDF upload, authenticated download, search/filter, unsupported and
oversized uploads, flashcards (generate/detail/update/review/delete), quizzes
(generate/fetch/grade/history), planner (plan/tasks/complete/delete), progress
aggregates, second-student isolation for documents/notes/flashcards/quizzes,
backend-unavailable probe, and post-logout rejection.

### 3.2 Step 9 memory script

```bash
python tests/e2e_memory.py
```

```
SUMMARY: 24 passed, 0 failed, 24 checks
```

Covered: personalization default, memory creation, retrieval during a relevant
request (`memories_used=1`), disabled personalization (`memories_used=0`),
listing, editing, duplicate rejection (409), secret-like rejection (400),
instruction-override rejection (400), cross-user isolation (read/modify/delete
denied), deletion, clear confirmation, and authentication requirement.

### 3.3 Step 11 system QA probe

Script: temporary `studyx_step11_qa.py` (not part of the repository) against
the same live backend.

```
SUMMARY: 31 passed, 0 failed, 31 checks
```

Covered: unauthenticated/invalid-token rejection, public skill catalogue
(metadata only), empty message validation, SQL-injection login and search,
all 9 intents, ~1.85 MB upload/download/search/delete, harness anonymous
access (401), non-admin execution (403), admin execution (202 → completed),
report download, secret scan, and authenticated non-admin read access.

## 4. AI agent results

### 4.1 Intent → skill mapping

| Message | Intent | Selected skill | Success |
|---|---|---|---|
| Solve 2x + 3 = 11 step by step. | `homework_help` | `homework_helper` | true |
| Generate notes for my biology lecture. | `generate_notes` | `ai_notes` | false (needs material) |
| Create flashcards for cell biology. | `generate_flashcards` | `flashcards` | false (needs material) |
| Give me a practice test on algebra. | `test_preparation` | `test_prep` | false (needs material) |
| Explain why the sky is blue. | `tutor_question` | `general_question` | true |
| Create a study plan for my math exam. | `create_study_plan` | `study_planner` | true |
| How am I doing with my progress? | `analyze_progress` | `progress_analysis` | true |
| According to the document, what is photosynthesis? | `document_question` | `general_question` | true |
| Hello there, who are you? | `general_question` | `general_question` | true |
| xqzv plorb | `general_question` | `general_question` | true |

The three `false` results are correct behaviour: with the deterministic
MockProvider, note/flashcard/quiz generation requires pasted material. The
skills return a structured, actionable message instead of fabricating content.

### 4.2 Negative paths

| Request | Result |
|---|---|
| Notes without material | `success=false`, message asks for 60+ characters or an uploaded document |
| Flashcards from a topic only | `success=false`, explains the MockProvider limitation |
| Quiz from a topic only | `success=false`, message explains the 80+ character requirement |

The third message was originally `Tool 'quiz_generator' failed:
SkillUnavailableError` (BUG-11-001). It now reads:

> The 'test_prep' skill could not complete your request: Quiz generation from
> a topic alone needs a real LLM provider. With the deterministic MockProvider,
> paste the study material (80+ characters) so questions can be extracted from it.

### 4.3 Provider honesty

Every response carries `provider="mock"`. The harness report records
`provider mode: mock`. Code paths that require a real LLM (topic-only content
generation) fail with `SkillUnavailableError` rather than producing invented
academic content.

## 5. Harness evaluation results

Command:

```bash
cd backend
python -m app.harness.runner --suite all
```

Final run (after the fix):

```
Run id:   harness-20261205T163802Z-468
Provider: mock
Total: 60  Passed: 59  Failed: 0  Skipped: 1
Pass rate (passed / executed): 100.00%
Average duration: 306.1 ms
  intent_routing_accuracy: 100.00%
  skill_execution_success_rate: 100.00%
  tool_execution_success_rate: 100.00%
  memory_retrieval_success_rate: 100.00%
  response_validation_success_rate: 100.00%
  security_test_pass_rate: 100.00%
```

The single skip is `web_search_reports_unavailable`: no `WEB_SEARCH_PROVIDER`
and API key are configured, so the harness reports the tool as unavailable
instead of claiming it works. Skipped scenarios are excluded from the
pass-rate denominator.

Category counts: routing 10, skills 8, tools 11, memory 7, security 12,
output 6, regression 6 (total 60).

Reports generated and preserved:

- `backend/reports/harness/harness-20261205T163802Z-468.json`
- `backend/reports/harness/harness-20261205T163802Z-468.md`

Earlier reports from 2026-12-05 remain in the directory (append-only history),
including `harness-20261205T163325Z-324` (59/0/1, average 329.5 ms) and the
Step 10 run `harness-20261205T083004Z-206`.

Harness API check (live, admin account):

```
POST /api/v1/harness/run {"category":"routing"} → 202 queued
GET  /api/v1/harness/runs/{id} → completed, 10/10 passed, 0 failed, 0 skipped
GET  /api/v1/harness/runs/{id}/report → 200, Markdown, no secrets
anonymous GET /runs, /runs/{id}, /runs/{id}/report → 401
non-admin POST /run → 403
```

## 6. Frontend results

### 6.1 Component / integration tests

```bash
cd frontend
npm test -- --run
```

```
Test Files  10 passed (10)
     Tests  39 passed (39)
  Duration  187.28s
```

Covered: app shell (unauthenticated redirect, session restore, sidebar
navigation to every page, mobile drawer, desktop sidebar collapse, 404),
login/registration validation and errors, dashboard real stats/empty state/
partial failure, assistant message flow and failure retry, documents empty
state and upload validation, flashcards viewer/review, quiz answering and
history, harness metrics and run flow, API error extraction, and service
contract paths.

### 6.2 Production build

```bash
npm run build
```

```
✓ 2105 modules transformed
dist/assets/index-B7qoYdXn.css   37.92 kB │ gzip:  7.26 kB
dist/assets/index-CB7Un5LH.js   845.54 kB │ gzip: 243.78 kB
✓ built in 36.63s
```

`tsc --noEmit` passed. Vite warns that the JS chunk exceeds 500 kB; this is an
advisory, not an error (see performance report).

### 6.3 Live browser smoke test

Frontend: Vite dev server at `http://127.0.0.1:5199`; backend
`http://127.0.0.1:8000` with `data/step11_ui.db`; CORS configured for 5199.

| Check | Result |
|---|---|
| Register new account via UI | PASS — redirected to `/dashboard`, greeting shown |
| Authenticated dashboard | PASS — profile name/avatar visible, no error alert |
| Harness Dashboard loads | PASS — "Evaluation Dashboard" heading |
| Run Routing category from UI | PASS — run `harness-20261205T163130Z-471`, 10/10 passed, 100%, completed |
| Navigate all 9 main pages | PASS — every page rendered a heading, no blank screen or error boundary |
| Settings Personalization & Memory | PASS — toggle and "No memories saved" empty state visible |
| Unexpected red error alerts | None |

Notes: the dashboard shows the display name rather than the email; the email
is visible on Settings. A pre-existing listener on `[::1]:5173` served 404s in
this environment, so the live smoke test used port 5199 with an explicit CORS
allow-list. This is an environment detail, not an application defect.

## 7. Database integrity

Read-only checks on `data/step11_e2e.db` after the E2E runs:

```
tables (16): agent_execution_logs, agent_memories, document_chunks,
flashcard_sets, flashcards, homework_sessions, learning_progress, notes,
quiz_attempts, quiz_questions, quizzes, study_documents, study_plans,
study_tasks, user_profiles, users

PRAGMA foreign_key_check: OK (no violations)

orphan checks:
  document_chunks without document: 0
  flashcards without set:            0
  quiz_questions without quiz:       0
  study_tasks without plan:          0
  agent_memories without user:       0

users: 18   user_profiles: 18
```

Observed row counts (final snapshot; the E2E scripts were re-run, so test rows
accumulate): 77 execution logs, 8 homework sessions, 2 notes, 2 flashcard sets
with 2 cards, 2 quizzes with 6 questions and 2 attempts, 2 documents, 9 study
plans with 69 tasks, 6 progress rows, 18 users with 18 profiles.

## 8. Workflow verification (A–I)

| Workflow | Result | Evidence |
|---|---|---|
| A. Registration → login → dashboard → profile | PASS | E2E + live browser registration |
| B. Homework assistance | PASS | Intent probe selects `homework_helper`; response returned; homework sessions persist |
| C. AI notes generate/save/reopen/update | PASS | E2E notes generate, update, list |
| D. Flashcards create/review/delete | PASS | E2E SRS box 1→2, delete verified |
| E. Test preparation generate/answer/score | PASS | E2E score 66.67%, attempt history |
| F. Study planning create/complete/delete | PASS | E2E 14 tasks, status update, delete |
| G. Memory and personalization | PASS | E2E memories_used 1 → 0, isolation enforced |
| H. Document upload/search/delete | PASS | E2E PDF + QA 1.85 MB text; 404 after delete |
| I. Harness dashboard run/report/authorisation | PASS | Live browser 10/10; API 202/403; report 200 |

Not verified end-to-end through the browser: homework submission form, notes
generation form, quiz answering, and planner forms. These are covered by
frontend component tests and backend E2E API checks; the live browser smoke
test only confirmed that the pages render correctly.

## 9. Raw evidence logs

| Log | Content |
|---|---|
| `backend/reports/pytest_step11.log` | First full backend run (205 passed) |
| `backend/reports/pytest_step11_final.log` | Final backend run (206 passed) |
| `backend/reports/e2e_step8_step11.log` | 40-check HTTP E2E |
| `backend/reports/e2e_memory_step11.log` | 24-check memory E2E |
| `backend/reports/system_qa_step11.log` | 31-check Step 11 probe |
| `backend/reports/intent_skill_map_step11.log` | Intent/skill matrix |
| `backend/reports/negative_paths_step11_after_fix.log` | Actionable failure messages |
| `backend/reports/db_integrity_step11.log` | Table/orphan checks |
| `backend/reports/performance_step11.log` | Timed HTTP measurements |
| `backend/reports/harness_step11_final.log` | Final harness CLI output |
| `frontend/test_step11.log` | Vitest output |
| `frontend/build_step11.log` | TypeScript + Vite build output |

## 10. Deviations from the plan

- A live listener on `[::1]:5173` returned 404 for every path, so the browser
  smoke test ran on `127.0.0.1:5199` with a CORS allow-list instead of 5173.
- The first backend run after the fix failed one provider-error test; the fix
  was narrowed and the suite re-run. No test was changed to hide the failure.
- The harness average scenario duration varied between runs (641.7 ms earlier,
  329.5 ms final) because of machine load; both are reported, and the
  performance report explains that timings are indicative, not benchmarks.
