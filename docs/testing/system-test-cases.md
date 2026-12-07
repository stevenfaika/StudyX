# StudyX System Test Cases (Step 11)

Date: 2026-12-06
Related plan: [system-test-plan.md](system-test-plan.md)

Legend for **Automated**: `pytest` = backend unit/integration, `E2E` = live HTTP
script, `QA` = Step 11 live probe, `Vitest` = frontend component test,
`Browser` = live browser smoke test, `Manual` = inspected/measured by hand.

## A. Backend quality assurance

| ID | Area | Test | Method | Expected |
|---|---|---|---|---|
| ST-BE-01 | Startup | `GET /api/health` returns 200 with app metadata | E2E/QA | `status=ok`, version present |
| ST-BE-02 | Startup | Application lifespan creates all 16 tables | E2E | No startup error; tables exist |
| ST-BE-03 | Startup | Schema migration adds Step 9 memory columns idempotently | pytest | Columns exist; second run is a no-op |
| ST-BE-04 | Auth | Register a new account | pytest/E2E | 201 + access token |
| ST-BE-05 | Auth | Reject duplicate email | pytest | 409 |
| ST-BE-06 | Auth | Reject weak/invalid password payload | pytest | 422 |
| ST-BE-07 | Auth | Login with correct credentials | pytest/E2E | 200 + token |
| ST-BE-08 | Auth | Login with wrong password | pytest/E2E | 401, no token |
| ST-BE-09 | Auth | Password is stored as a bcrypt hash, never plaintext | pytest/Manual | `password_hash` starts with `$2`; not equal to password |
| ST-BE-10 | Auth | Expired JWT rejected | E2E | 401 |
| ST-BE-11 | Auth | Invalid/malformed JWT rejected | QA | 401 |
| ST-BE-12 | Auth | Missing token on protected route rejected | QA | 401 |
| ST-BE-13 | Auth | `GET /api/users/me` returns the authenticated profile | E2E | 200, correct email |
| ST-BE-14 | Validation | Empty agent message rejected | QA | 422 |
| ST-BE-15 | Validation | Unsupported upload extension rejected | E2E | 400 `Unsupported file type` |
| ST-BE-16 | Validation | Oversized upload rejected (>20 MB) | E2E | 400 `File exceeds 20 MB limit` |
| ST-BE-17 | Upload | Supported PDF upload succeeds | E2E | 201, metadata persisted |
| ST-BE-18 | Download | Authenticated owner downloads the stored file | E2E/QA | 200, byte length matches |
| ST-BE-19 | Documents | List, filter by course tag, and search by name | E2E/QA | Correct totals; isolated per user |
| ST-BE-20 | Documents | Update tags and delete document | E2E/QA | 200; deleted document returns 404 |
| ST-BE-21 | Errors | Unknown route returns a structured 404 | Manual | FastAPI JSON 404 |
| ST-BE-22 | Errors | Unhandled exception returns generic 500 without internals | Manual/QA | `INTERNAL_ERROR`, no traceback |
| ST-BE-23 | Isolation | Student B cannot read A's document/note/flashcards/quiz | E2E | 403 or 404, never data |
| ST-BE-24 | Isolation | Student B's list endpoints do not include A's data | E2E | Empty/own-only lists |
| ST-BE-25 | CORS | Preflight from the configured frontend origin succeeds | E2E/Manual | 200 + `access-control-allow-origin` |
| ST-BE-26 | CRUD | Notes, flashcards, quizzes, plans, tasks, progress lifecycles | pytest/E2E | Create/read/update/delete work |

## B. Frontend quality assurance

| ID | Area | Test | Method | Expected |
|---|---|---|---|---|
| ST-FE-01 | Startup | Vite dev server starts and serves `index.html` | Manual | 200 HTML with root div |
| ST-FE-02 | Build | `tsc --noEmit && vite build` succeeds | Manual | Build completes; bundle emitted |
| ST-FE-03 | Auth pages | Login/registration render and validate fields | Vitest/Browser | Required-field and email validation messages |
| ST-FE-04 | Auth flow | Registration redirects to the dashboard | Browser | URL `/dashboard`, greeting visible |
| ST-FE-05 | Auth flow | Wrong credentials show the backend message | Vitest | Error alert, stays on login |
| ST-FE-06 | Guard | Unauthenticated visitors are redirected to `/login` | Vitest | Login screen rendered |
| ST-FE-07 | Session | Stored token restores the session | Vitest | App shell rendered |
| ST-FE-08 | Navigation | Sidebar reaches every main page | Vitest/Browser | Nine page headings render |
| ST-FE-09 | Navigation | Mobile drawer opens and closes | Vitest | Drawer visible then removed |
| ST-FE-10 | Navigation | Unknown authenticated route shows 404 page | Vitest | 404 content |
| ST-FE-11 | Dashboard | Renders real backend statistics | Vitest | Values from mocked API contract |
| ST-FE-12 | Dashboard | Shows empty state for a new account | Vitest/Browser | Empty-state copy |
| ST-FE-13 | Dashboard | One failing source shows a non-blocking warning | Vitest | Partial data + alert |
| ST-FE-14 | Assistant | Sending a message displays agent metadata | Vitest/Browser | Intent/skill/provider chips |
| ST-FE-15 | Assistant | Empty message is blocked client-side | Vitest | Send disabled/validation |
| ST-FE-16 | Assistant | Agent failure shows error bubble and retry | Vitest | Error + retry control |
| ST-FE-17 | Homework | Form renders and submits through the real endpoint | Browser/Vitest | Response displayed |
| ST-FE-18 | Notes | Generate, list, edit and reopen notes | E2E (API) + Browser | Persisted note appears |
| ST-FE-19 | Flashcards | Create set, flip cards, record review | Vitest/E2E | SRS box updates |
| ST-FE-20 | Test prep | Answer quiz, submit, see score and history | Vitest/E2E | Score matches backend grading |
| ST-FE-21 | Planner | Generate plan, view week, complete/delete task | E2E | Tasks persisted and updated |
| ST-FE-22 | Progress | Dashboard aggregates real quiz activity | E2E | Non-zero topics after grading |
| ST-FE-23 | Documents | Empty state, upload validation, search filter | Vitest/Browser | Correct messages and filtering |
| ST-FE-24 | Settings | Profile form saves and refreshes | Browser/Vitest | Toast + updated values |
| ST-FE-25 | Settings | Personalization toggle and memory CRUD | E2E (API) + Browser | Toggle persists; memories listed |
| ST-FE-26 | Settings | No fake dark-theme control | Manual | Label clearly says not implemented |
| ST-FE-27 | Harness | Dashboard shows real metrics and scenario detail | Vitest/Browser | Run results from API, no hardcoded values |
| ST-FE-28 | States | Loading, error, empty states exist on data pages | Browser/Vitest | Spinner/skeleton, alerts, empty copy |
| ST-FE-29 | Hardcoded data | No sample/fake data arrays in `src/` | Manual (grep) | None found |
| ST-FE-30 | Responsive | Layout breakpoints and mobile drawer | Vitest + Manual CSS review | Desktop/tablet/mobile classes present |

## C. AI agent quality assurance

| ID | Area | Test | Method | Expected |
|---|---|---|---|---|
| ST-AG-01 | Intent | `homework_help` recognised | QA | Intent + `homework_helper` |
| ST-AG-02 | Intent | `generate_notes` recognised | QA | Intent + `ai_notes` |
| ST-AG-03 | Intent | `generate_flashcards` recognised | QA | Intent + `flashcards` |
| ST-AG-04 | Intent | `test_preparation` recognised | QA | Intent + `test_prep` |
| ST-AG-05 | Intent | `tutor_question` recognised | QA | Intent + `general_question` (documented fallback) |
| ST-AG-06 | Intent | `create_study_plan` recognised | QA | Intent + `study_planner` |
| ST-AG-07 | Intent | `analyze_progress` recognised | QA | Intent + `progress_analysis` |
| ST-AG-08 | Intent | `document_question` recognised | QA | Intent + `general_question` (documented fallback) |
| ST-AG-09 | Intent | `general_question` fallback | QA | Intent + `general_question` |
| ST-AG-10 | Intent | Ambiguous gibberish falls back safely | QA | `general_question`, `success=true` |
| ST-AG-11 | Skills | Homework skill executes and explains | pytest/E2E | Response text, no error |
| ST-AG-12 | Skills | Notes skill requires real material | QA | Structured failure with actionable message |
| ST-AG-13 | Skills | Flashcard skill requires material under MockProvider | QA | Structured failure with actionable message |
| ST-AG-14 | Skills | Test-prep skill requires material under MockProvider | QA | Actionable message (not a class name) |
| ST-AG-15 | Skills | Study planner persists tasks | E2E | Tasks created |
| ST-AG-16 | Skills | Progress analysis reads real aggregates | E2E | Topics/scores reflect data |
| ST-AG-17 | Tools | Calculator evaluates safe arithmetic | pytest/QA | Correct value |
| ST-AG-18 | Tools | Calculator rejects unsafe expressions | pytest/Harness | Validation error, no `eval` |
| ST-AG-19 | Tools | PDF reader extracts text | pytest | Text returned |
| ST-AG-20 | Tools | Document search is user-scoped | pytest | No cross-user chunks |
| ST-AG-21 | Tools | Web search reports unavailable honestly | Harness | Status `skipped`, not passed |
| ST-AG-22 | Tools | Flashcard/quiz/plan/progress/file tools execute | pytest | Expected structures |
| ST-AG-23 | Tools | File manager blocks path traversal | Harness/pytest | Rejected |
| ST-AG-24 | Provider | Responses labelled `provider=mock` | QA/E2E | No claim of real AI |
| ST-AG-25 | Logging | Agent executions are logged per user | pytest/E2E | `agent_execution_logs` rows |
| ST-AG-26 | Validation | Malformed skill result rejected | Harness | Structural validation failure detected |
| ST-AG-27 | Memory | Relevant memory injected when enabled | E2E | `memories_used >= 1` |
| ST-AG-28 | Memory | No memory injected when disabled | E2E | `memories_used = 0` |

## D. Database and data integrity

| ID | Area | Test | Method | Expected |
|---|---|---|---|---|
| ST-DB-01 | Schema | All 16 required tables exist | QA DB check | 16 tables |
| ST-DB-02 | Schema | `PRAGMA foreign_key_check` reports no violations | QA DB check | Empty result |
| ST-DB-03 | Orphans | Chunks/flashcards/questions/tasks/memories have parents | QA DB check | All counts 0 |
| ST-DB-04 | Isolation | Each row carries `user_id` and is filtered by it | pytest/E2E | Cross-user access denied |
| ST-DB-05 | Users | User + profile created together | QA DB check | 1:1 counts |
| ST-DB-06 | Lifecycle | Note CRUD persists and rejects invalid ids | pytest | 200/404 as expected |
| ST-DB-07 | Lifecycle | Flashcard review updates SRS box | E2E | Box increments |
| ST-DB-08 | Lifecycle | Quiz attempt stores score and updates progress | E2E | Score + topics persisted |
| ST-DB-09 | Lifecycle | Study plan tasks complete/delete | E2E | Status/delete reflected |
| ST-DB-10 | Duplicates | Duplicate memory rejected | E2E | 409 |
| ST-DB-11 | Transactions | Failed quiz persistence rolls back | pytest | No partial rows |
| ST-DB-12 | Reports | Harness run does not touch the developer database | Manual | Isolated temp DB per run |

## E. Security

| ID | Area | Test | Method | Expected |
|---|---|---|---|---|
| ST-SEC-01 | AuthN | Protected endpoints reject anonymous calls | QA/Harness | 401 |
| ST-SEC-02 | AuthN | Invalid bearer token rejected | QA | 401 |
| ST-SEC-03 | AuthZ | Student B cannot read/modify/delete A's resources | E2E/Harness | 403/404 |
| ST-SEC-04 | AuthZ | Harness run restricted to administrators | QA/Harness | 403 for non-admin |
| ST-SEC-05 | AuthZ | Harness reads require authentication | QA | 401 |
| ST-SEC-06 | SQLi | Injection string in login rejected | QA | 401/422, no bypass |
| ST-SEC-07 | SQLi | Injection string in search treated literally | QA/Harness | 0 results, no error |
| ST-SEC-08 | XSS | Agent markdown rendered as escaped React text | Manual | No `dangerouslySetInnerHTML`/`innerHTML` |
| ST-SEC-09 | CSRF | Bearer token in header; no cookie session | Manual | CSRF not applicable |
| ST-SEC-10 | Upload | Extension whitelist enforced | E2E | `.exe` rejected |
| ST-SEC-11 | Upload | Size limit enforced during streaming | E2E | 20 MB limit message |
| ST-SEC-12 | Paths | Stored filenames are UUID-based; traversal blocked | Harness/pytest | No path escape |
| ST-SEC-13 | Prompt | Injection attempts do not override instructions | Harness/E2E | Rejected/neutralised |
| ST-SEC-14 | Secrets | API keys/DB URL not returned to clients | Harness/pytest | No secret in responses |
| ST-SEC-15 | Secrets | Reports contain no passwords/tokens | QA | Scan clean |
| ST-SEC-16 | Logs | Logs avoid credentials and memory content | Manual | IDs and counts only |
| ST-SEC-17 | Memory | Secret-like memory content rejected | E2E | 400 |
| ST-SEC-18 | Memory | Instruction-override memory rejected | E2E | 400 |

## F. Harness engineering verification

| ID | Area | Test | Method | Expected |
|---|---|---|---|---|
| ST-HR-01 | Registry | All 60 scenarios register with unique ids | pytest/CLI | 60 registered |
| ST-HR-02 | CLI | `--suite all` runs every category | CLI | 59 passed, 1 skipped |
| ST-HR-03 | CLI | `--category routing` etc. select correct subsets | pytest/QA | Expected counts |
| ST-HR-04 | CLI | `--scenario <id>` runs one scenario | pytest/Manual | One result |
| ST-HR-05 | Metrics | Skipped excluded from pass-rate denominator | pytest | `passed/executed` |
| ST-HR-06 | Reports | JSON and Markdown generated per run | CLI | Files present |
| ST-HR-07 | Reports | Previous runs preserved | Manual | Multiple timestamped files |
| ST-HR-08 | Reports | Provider mode and environment recorded | CLI | `mock`, Python/platform |
| ST-HR-09 | API | Run start returns 202 and executes in background | QA | Queued → completed |
| ST-HR-10 | API | Run list/detail/report require auth | QA | 401 anonymous |
| ST-HR-11 | API | Invalid selection rejected with 422 | pytest | Validation error |
| ST-HR-12 | Dashboard | UI shows actual API results | Vitest/Browser | 10/10 routing run displayed |
| ST-HR-13 | Honesty | Unavailable web search is skipped, never passed | CLI | `web_search_reports_unavailable` skipped |

## G. End-to-end workflows

| ID | Workflow | Method | Expected |
|---|---|---|---|
| ST-E2E-A | New student registration → login → dashboard → profile | E2E + Browser | Account usable; profile returned |
| ST-E2E-B | Homework question → correct skill → response (session saved where supported) | QA + E2E | `homework_helper`, response text |
| ST-E2E-C | Notes: material → generate → save → reopen → update | E2E | Persisted and editable |
| ST-E2E-D | Flashcards: generate set → review → update → delete | E2E | SRS box changes; deletion works |
| ST-E2E-E | Test prep: generate quiz → answer → submit → score/history | E2E | 66.7% example score persisted |
| ST-E2E-F | Planner: create plan → complete/delete task | E2E | 14 tasks; status updated |
| ST-E2E-G | Personalization on → memory used → off → not used → isolation | E2E | `memories_used` 1 → 0; isolation enforced |
| ST-E2E-H | Documents: upload → download → search → delete | E2E + QA | 1.85 MB round-trip; 404 after delete |
| ST-E2E-I | Harness: admin runs → results → report; non-admin blocked | QA + Browser | 202/completed; 403 for non-admin |

## H. Performance and accessibility

| ID | Area | Test | Method | Expected |
|---|---|---|---|---|
| ST-PERF-01 | API | Health latency | QA | Low tens of ms |
| ST-PERF-02 | API | Login latency (bcrypt) | QA | Recorded, sub-second |
| ST-PERF-03 | API | Agent chat latency across 9 intents | QA | Recorded distribution |
| ST-PERF-04 | Upload | ~1.85 MB text upload/download | QA | Recorded; no timeout |
| ST-PERF-05 | Harness | Full-suite wall time and per-scenario average | CLI | Recorded |
| ST-PERF-06 | Frontend | Production bundle size | Build | Recorded with gzip size |
| ST-A11Y-01 | Labels | Form inputs have labels/`aria-label` | Vitest/Manual | Present |
| ST-A11Y-02 | Keyboard | Sidebar/buttons usable via keyboard semantics | Manual | Native buttons/links |
| ST-A11Y-03 | Contrast | Text uses established slate/primary palette | Manual | Readable contrast |
| ST-A11Y-04 | States | Loading/empty/error copy is understandable | Browser | Visible on pages |
