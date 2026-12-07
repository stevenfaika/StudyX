# StudyX Frontend — Test Results (Step 7)

**Date:** 2026-12-01
**Environment:** Windows 10/11 · Node v22.14.0 · npm 10.9.2 · Chrome (browser agent)

## 1. Static verification

```
cd frontend
npx tsc --noEmit      → exit 0 (no type errors, strict mode)
npm run build         → exit 0
```

Build output (production):

```
dist/index.html                    0.91 kB  (gzip 0.49 kB)
dist/assets/index-DsNOB2CF.css    36.55 kB  (gzip 7.14 kB)
dist/assets/index-_j0rpSVb.js    819.25 kB  (gzip 237.08 kB)
✓ built in 27.07 s
```

Warning (non-fatal): the JS chunk exceeds Vite's 500 kB advisory because
Recharts and all routes are bundled into one chunk. This is a performance
optimisation item, not a failure.

## 2. Unit / integration tests — actual run

```
cd frontend
npx vitest run
```

Actual result:

```
Test Files  8 passed (8)
     Tests  31 passed (31)
  Duration  80.79s (transform 10.67s, setup 25.60s, tests 36.52s)
```

Per file:

| File | Tests | Result |
|---|---|---|
| `src/test/app.test.tsx` | 6 | ✅ passed |
| `src/test/login.test.tsx` | 4 | ✅ passed |
| `src/test/assistant.test.tsx` | 4 | ✅ passed |
| `src/test/dashboard.test.tsx` | 3 | ✅ passed |
| `src/test/flashcards.test.tsx` | 3 | ✅ passed |
| `src/test/quiz.test.tsx` | 3 | ✅ passed |
| `src/test/documents.test.tsx` | 4 | ✅ passed |
| `src/test/api-errors.test.tsx` | 4 | ✅ passed |

### Failures observed and fixed during development

The first runs produced 13 failures. Each was a real defect in the test or the
app, and none were suppressed:

1. **Label assertions** — `getByLabelText('Email')` did not match because the
   required marker `*` is part of the label; tests now use `/^Email/` and the
   fields remain correctly associated.
2. **Dashboard “unavailable” assumptions** — the dashboard service uses
   `Promise.allSettled`, so it resolves with an error list instead of rejecting;
   tests now assert the partial-failure warning and the real greeting.
3. **Async timing** — several assertions ran before the mocked promise resolved
   (Recharts transform is slow on a cold run); increased RTL `asyncUtilTimeout`
   to 5 s and used `findBy*` correctly.
4. **Ambiguous accessible names** — collapsing the sidebar keeps `title`
   tooltips on links, so role-name queries still matched; the test now checks
   visible label text. Documents search input was renamed to
   “Search my documents” to avoid clashing with the topbar search.
5. **Fixtures** — a completed planner task is not “upcoming”, so the test now
   asserts the pending task; progress text is a single node and required a
   regex (`Card 1 of 2`).
6. **Axios interceptor test typing** — the 401 test now builds a full
   `InternalAxiosRequestConfig` with `AxiosHeaders`, matching Axios 1.7 types.

No tests were skipped, deleted, or weakened to obtain the green run.

## 3. Live backend contract smoke test

The StudyX backend was started from `backend/` and exercised with real HTTP
requests using a freshly registered student:

```
GET  /api/health                     200 {"status":"ok","app_name":"StudyX",...}
POST /api/auth/register              200 token issued
GET  /api/users/me                   200 display_name="Frontend Check", daily_study_hours=3
POST /api/v1/agent/chat              200 intent=tutor_question provider=mock status=completed
GET  /api/documents?page=1           200 meta.total=0
GET  /api/notes?page=1               200 meta.total=0
GET  /api/quizzes?page=1             200 meta.total=0
GET  /api/flashcards/sets?page=1     200 meta.total=0
GET  /api/planner/week               200 7 days returned
GET  /api/progress/dashboard         200 {"mastery_trend":[],"retention_rate":0.0,...}
GET  /api/v1/agent/skills            200 7 skills: homework_helper, ai_notes, flashcards,
                                          test_prep, study_planner, progress_analysis,
                                          general_question
```

The agent response confirmed the mock provider path works end-to-end and is
clearly labelled in the UI.

## 4. Browser verification (real Chrome)

The production build was served statically and exercised with the browser agent.

**Run 1 — authentication and dashboard**

- `/login` renders StudyX branding, email/password fields and register link.
- Registration with `fe.auto.7431@example.com` redirects to `/dashboard`.
- Sidebar shows Dashboard, AI Study Assistant, Homework Helper, AI Notes,
  Flashcards, Test Preparation, Study Planner, Progress Analysis, My Documents,
  Settings; profile shows “Frontend Check”.
- `browser_console_messages()` → `[]` (no console errors).
- Screenshots captured for login and dashboard.

**Run 2 — agent chat and pages**

- `/assistant`: sent “Explain photosynthesis briefly”; `POST
  /api/v1/agent/chat` returned HTTP 200, a visible answer appeared with
  `Intent: Tutor Question · Skill: General Question · Provider: mock ·
  Status: completed`.
- `/documents`: heading, Upload document button, search/filter controls, and
  “No documents uploaded yet” empty state; `GET /api/documents` 200.
- `/planner`: Week view / Today tabs, Create study plan button, statistics and
  empty state; `GET /api/planner/week` and `/today` 200.
- All 13 captured network requests returned 200; console errors `[]`.

## 5. Environment notes

- Ports 8000/8001/8010 on this machine are occupied by unrelated services
  (their OpenAPI does not contain StudyX routes). The backend was therefore
  verified on port 8123 and `frontend/.env.local` points
  `VITE_API_BASE_URL` at `http://localhost:8123` for this machine only. The
  committed default remains `http://localhost:8000`.
- An interactive mobile-viewport browser pass was not run; the responsive
  sidebar drawer and collapse behaviour are covered by APP-04/APP-05 in jsdom,
  and the layout uses Tailwind breakpoints (`lg`, `xl`) verified in the desktop
  screenshots.

## 6. Summary

| Check | Result |
|---|---|
| TypeScript strict compile | ✅ pass |
| Production build | ✅ pass (chunk-size warning only) |
| Vitest suite | ✅ 31/31 pass (8 files) |
| Backend contract smoke test | ✅ all endpoints used by the UI respond |
| Browser console | ✅ no errors during login, dashboard, chat, documents, planner |
| Responsive automated test | ✅ drawer + collapse; mobile visual pass not run |

## 7. Step 8 addendum (2026-12-03)

A ninth test file, `src/test/services-contract.test.ts` (4 tests), was added
during integration work. Current totals:

```
Test Files  9 passed (9)
     Tests  35 passed (35)
  Duration  101.51s
```

`vite.config.ts` now sets `testTimeout`/`hookTimeout` to 20 s. The earlier 5 s
timeouts were caused by CPU contention from concurrently running servers, not
by failing assertions. End-to-end API and browser results live in
`integration-test-results.md`.

