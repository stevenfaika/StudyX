# Integration Test Results — Step 8

Executed on 2026-12-03 against a live FastAPI backend and the built React SPA.
Nothing below is hypothetical: every number comes from a command run in this
session.

Environment:

- OS: Windows, PowerShell 5.1
- Backend: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8124`
  with `DATABASE_URL=sqlite+aiosqlite:///./data/step8_e2e.db` (dedicated DB)
- Frontend tests: Vitest 2.1.8 + jsdom
- HTTP harness: `backend/tests/e2e_step8.py` (httpx, no mocks)

---

## 1. Backend regression suite

```
python -m pytest tests -q
176 passed, 51 warnings in 64.05s
```

All pre-existing Step 1–7 tests still pass after the Step 8 backend changes
(new endpoints, `q` search parameter, CORS configuration, eager-load fix).

## 2. Frontend suite

```
npm run test
Test Files  9 passed (9)
     Tests  35 passed (35)
  Duration  101.51s
```

Includes the new `src/test/services-contract.test.ts` (4 tests) covering:

- multipart upload posts `FormData` to `/api/documents` without forcing a
  boundary-less `Content-Type`;
- `PATCH /api/flashcards/{id}` and `DELETE /api/flashcards/{id}`;
- `DELETE /api/planner/tasks/{id}`;
- a failed login (401 with no token) does **not** emit a session-expired event.

> Note: an earlier run of the suite failed 11 tests with 5 s timeouts because
> the backend test suite and three servers were running concurrently on the
> same machine. With the machine unloaded and `testTimeout: 20_000` configured,
> all tests pass. No test logic was weakened.

## 3. End-to-end API journey (40 checks)

Command:

```powershell
python tests/e2e_step8.py
```

Result:

```
SUMMARY: 40 passed, 0 failed, 40 checks
```

Full list:

```
[PASS] health endpoint
[PASS] CORS preflight allows the configured frontend origin — status=200 origin=http://localhost:5173
[PASS] register student A
[PASS] registration returns a bearer token
[PASS] GET /api/users/me returns the profile — status=200
[PASS] invalid login is rejected with 401 — Invalid email or password
[PASS] unauthorized request without a token is rejected
[PASS] expired token is rejected with 401
[PASS] new account returns empty lists and zeroed dashboard — documents=0 notes=0
[PASS] agent chat returns a real response with intent/skill/provider — intent=tutor_question skill=general_question provider=mock
[PASS] agent response reports the authenticated user only through the token
[PASS] notes are generated and persisted — status=200 notes=1
[PASS] saved note can be updated
[PASS] PDF upload succeeds — id=1, BIO-201, 958 bytes
[PASS] authenticated document download returns the stored file — status=200 bytes=958
[PASS] server-side document search filters by course tag — hit=1 miss=0
[PASS] unsupported upload type is rejected — Unsupported file type 'exe'. Allowed: pdf, txt, md
[PASS] oversized upload is rejected — File exceeds 20 MB limit
[PASS] flashcards are generated and persisted — status=200 sets=1
[PASS] flashcard set detail returns its cards
[PASS] flashcard can be updated
[PASS] flashcard review updates the SRS box — box=2
[PASS] flashcard can be deleted — before=2 after=1
[PASS] quiz is generated and persisted — status=200 quizzes=1
[PASS] quiz questions are retrievable and include answer keys
[PASS] quiz answers are graded and the attempt is saved — score=66.67%
[PASS] quiz attempt history is listed — total=1
[PASS] study plan creates real tasks — status=200 tasks=14
[PASS] study task can be marked completed
[PASS] study task can be deleted
[PASS] progress topics reflect graded quiz activity — topics=3
[PASS] progress dashboard reports real aggregates — avg_quiz_score=66.67
[PASS] register second student
[PASS] student B cannot read student A's document — status=403
[PASS] student B cannot read student A's note — status=404
[PASS] student B cannot read student A's flashcard set — status=404
[PASS] student B cannot read student A's quiz — status=404
[PASS] student B sees an empty workspace (no leakage) — total=0
[PASS] backend-unavailable probe raises a network error — ReadTimeout
[PASS] requests without a token after logout are rejected
```

The journey covers the required order: register → login → dashboard (empty
state) → assistant question → notes generation → PDF upload → flashcards →
quiz generation and submission → study plan → task completion → progress →
logout.

## 4. Failure found during execution (and fixed)

First run: **34 passed, 1 failed**.

```
[FAIL] flashcards are generated and persisted — status=200 sets=0
```

Root cause in the server log:

```
ERROR [studyx] Unhandled exception on GET /api/flashcards/sets:
greenlet_spawn has not been called ... MissingGreenlet
```

`FlashcardService.list_sets` accessed the lazy `FlashcardSet.flashcards`
relationship while building `card_count`, which performs implicit IO outside
the async greenlet. Fix: eager-load the relationship in
`app/repositories/resource_repositories.py` with
`selectinload(FlashcardSet.flashcards)`.

Re-run after restarting the backend on a fresh database:

```
SUMMARY: 40 passed, 0 failed, 40 checks
```

This was a genuine integration defect that the SPA's empty state had hidden.

## 5. CORS verification

```
OPTIONS /api/v1/agent/chat
Origin: http://localhost:5173
Access-Control-Request-Method: POST
Access-Control-Request-Headers: authorization,content-type

→ 200
access-control-allow-origin: http://localhost:5173
```

Requests from an origin not in `FRONTEND_ORIGINS` receive no
`access-control-allow-origin` header, so browsers block them.

## 6. Frontend ↔ backend UI verification

Executed in a real browser against the production build (`dist/`) served on
`http://127.0.0.1:5400`, with the API on `http://localhost:8124` and the origin
allowed by `FRONTEND_ORIGINS`. Results are in section 7.

## 7. Browser verification of the integrated SPA

| Step | Result |
|---|---|
| Load `/register` and create an account | PASS — redirected to `/dashboard` |
| Dashboard greeting shows the profile display name | PASS — "Good afternoon, UI Check" |
| Sidebar lists all 10 navigation items | PASS |
| No error banner on dashboard | PASS |
| Send "Explain photosynthesis briefly" in the assistant | PASS — real HTTP 200 response rendered |
| Intent / skill / provider badges | PASS — "Tutor Question", "General Question", "mock", "completed" |
| Mock-provider warning displayed, not hidden | PASS |
| Error bubble after a successful request | None present |

Documented flows that this round verified at the API level rather than through
clicks (40/40 checks): document upload/download/search, flashcard
generate/review/edit/delete, quiz generation/grading, plan creation and task
completion/deletion, progress aggregation, second-student isolation, logout
rejection. The corresponding UI controls were exercised in the Step 7 browser
pass and remain covered by the 35 component tests.

## 8. Known limitations observed

- `LLM_PROVIDER` defaults to `mock`; responses are deterministic and the UI
  labels them as such. No real model key is committed.
- Bearer tokens live in `localStorage`; no refresh-token flow exists, so a
  session ends when `ACCESS_TOKEN_EXPIRE_MINUTES` elapses.
- Planner tasks support status changes and deletion, not title/duration edits.
- `GET /api/flashcards/due` returns the due list; the dashboard's
  `total_flashcards_studied` is that due count, labelled honestly.
- The production bundle is a single ~819 kB chunk (Recharts + Router), which
  triggers Vite's advisory; it does not affect correctness.
