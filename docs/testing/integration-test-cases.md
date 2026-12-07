# Integration Test Cases — Step 8

Scope: real HTTP communication between the React SPA and the FastAPI backend.
No mocked API responses are used in the end-to-end suite; the automated harness
is `backend/tests/e2e_step8.py` (run against a dedicated database).

Legend: **ID** · *Area* · **Precondition** · **Steps** · **Expected**

---

## A. API configuration and CORS

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-01 | Health reachable | `GET /api/health` | `200 {"status":"ok"}` |
| INT-02 | CORS preflight for JSON | `OPTIONS /api/v1/agent/chat` with `Origin: http://localhost:5173`, requested headers `authorization,content-type` | `200/204`, `access-control-allow-origin` equals the configured origin |
| INT-03 | CORS does not echo arbitrary origins | Send `Origin: https://evil.example` | No `access-control-allow-origin` for that origin |
| INT-04 | Base URL from env | Start frontend without `VITE_API_BASE_URL` | Requests go to `http://localhost:8000` (documented default) |
| INT-05 | Network error message | Point `VITE_API_BASE_URL` at a closed port and load a page | Error state with a readable message, no crash, Retry available |
| INT-06 | Timeout | Backend stops responding | Request fails after the configured timeout with a readable message |

## B. Authentication

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-10 | Registration | `POST /api/auth/register` with new email | `201`, `access_token` present |
| INT-11 | Duplicate email | Register the same email twice | `409`, message shown under the email field |
| INT-12 | Login | `POST /api/auth/login` with valid credentials | `200`, token stored, redirect to `/dashboard` |
| INT-13 | Invalid login | Wrong password | `401`; form shows "Invalid email or password"; **no** session-expired event |
| INT-14 | Missing token | `GET /api/users/me` without header | `401` |
| INT-15 | Expired token | Sign a token with `exp` in the past, call `/api/users/me` | `401` |
| INT-16 | Session expiry in SPA | Corrupt/expire token, navigate | Token cleared, user lands on `/login` |
| INT-17 | Logout | Click Logout | Token removed, `/login` shown, subsequent protected calls fail |
| INT-18 | Identity from token | Inspect agent/planner calls | No `user_id` in request body; rows are scoped by token subject |

## C. AI Study Assistant

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-20 | Real agent response | Send "Explain photosynthesis briefly." | `200` with `intent`, `selected_skill`, `provider`, `response`; UI renders all four |
| INT-21 | Empty message blocked | Click Send with blank input | No HTTP request; inline validation |
| INT-22 | Failure + retry | Force a backend 500/offline, then restore | Error bubble with Retry; Retry succeeds |
| INT-23 | Warnings surfaced | Use mock provider | Fallback warning displayed verbatim |
| INT-24 | No fabricated answers | Inspect behaviour when backend fails | Only error UI, never a synthetic answer |

## D. Documents

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-30 | Upload PDF | Multipart upload with `course_tag` | `201`, metadata matches file |
| INT-31 | Reject wrong type | Upload `.exe` | `400`, "Unsupported file type" |
| INT-32 | Reject oversize | Upload 21 MB pdf | `400`, "File exceeds 20 MB limit" |
| INT-33 | Client-side size/type guard | Select 21 MB file in the modal | Blocked before request |
| INT-34 | Download | `GET /api/documents/{id}/file` with token | `200`, bytes identical to upload |
| INT-35 | Search | `GET /api/documents?q=BIO-201` and a miss | Hit count 1 / miss count 0 |
| INT-36 | Delete | `DELETE /api/documents/{id}` | `200`, item gone from list |
| INT-37 | Cross-user access | Student B requests A's document | `403` |

## E. Notes

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-40 | Generate | Agent chat with `source_text`, `topic`, `title` | `200`; a Note row is persisted |
| INT-41 | List | `GET /api/notes` | New note appears with correct title |
| INT-42 | Update | `PUT /api/notes/{id}` new title | `200`, title changed |
| INT-43 | Delete | `DELETE /api/notes/{id}` | `200`, gone from list |
| INT-44 | Cross-user access | Student B `GET /api/notes/{id}` | `404` |

## F. Flashcards

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-50 | Generate deck | Agent chat with `source_text`, `count`, `difficulty` | `200`; set + cards persisted |
| INT-51 | List sets | `GET /api/flashcards/sets` | `200` with `items`, correct `card_count` (regression: used to 500) |
| INT-52 | Set detail | `GET /api/flashcards/sets/{id}` | `200`, `flashcards[]` populated |
| INT-53 | Flip interface | Open a set in the SPA | Front/back toggle, arrows, shuffle, keyboard space |
| INT-54 | Review | `POST /api/flashcards/{id}/review` `{remembered:true}` | `200`, `box` increases, next review date moves out |
| INT-55 | Edit card | `PATCH /api/flashcards/{id}` with new front/back | `200`, values persisted |
| INT-56 | Delete card | `DELETE /api/flashcards/{id}` | `200`; detail list shrinks by one |
| INT-57 | Cross-user set | Student B `GET /api/flashcards/sets/{id}` | `404` |

## G. Quizzes

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-60 | Generate quiz | Agent chat with `question_types`, `count` | `200`; quiz + questions persisted |
| INT-61 | Retrieve questions | `GET /api/quizzes/{id}` | `200`, each question has `correct_answer` |
| INT-62 | Submit attempt | `POST /api/quizzes/{id}/attempt` | `200`, `score_percentage`, attempt id |
| INT-63 | Attempt history | `GET /api/quizzes/attempts` | Total increases by one |
| INT-64 | Answer validation | Submit unknown question index | `400/422`, error shown |
| INT-65 | Cross-user quiz | Student B `GET /api/quizzes/{id}` | `404` |

## H. Study planner

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-70 | Create plan | Agent chat with `subjects`, `deadline`, `daily_hours` | `200`; tasks created |
| INT-71 | Week view | `GET /api/planner/week` | Tasks grouped by date |
| INT-72 | Today view | `GET /api/planner/today` | Today's tasks only |
| INT-73 | Complete task | `PATCH /api/planner/tasks/{id}` `{status:"completed"}` | `200`, status updated |
| INT-74 | Delete task | `DELETE /api/planner/tasks/{id}` | `200`, task absent from week view |
| INT-75 | Invalid status | `PATCH` with `status:"done"` | `422` validation error |

## I. Progress and dashboard

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-80 | Topics after quiz | Take a quiz, then `GET /api/progress/topics` | Topics reflect graded activity |
| INT-81 | Dashboard aggregates | `GET /api/progress/dashboard` | `avg_quiz_score`, `mastery_trend` present and numeric |
| INT-82 | Empty state | Fresh account | Zeroed stats, empty-state copy, no fabricated numbers |
| INT-83 | Partial failure | Fail one dashboard source | Other panels render, warning banner lists failed source |

## J. Data isolation and resilience

| ID | Case | Steps | Expected |
|---|---|---|---|
| INT-90 | Second student empty | Register B, list documents/notes | Total 0 |
| INT-91 | No cross-user leakage | B lists sets/quizzes/documents | None of A's records appear |
| INT-92 | Backend unavailable | Stop backend, reload app | Error states with retry, no dummy data |
| INT-93 | Empty API responses | Fresh account on every page | Purposeful empty states |
| INT-94 | Upload duplicate guard | Double-click upload | Button disabled while in flight; one request |
| INT-95 | Disabled states | Submit long-running agent request | Buttons show loading/disabled until settled |
| INT-96 | Mobile usability | 375 px viewport | Sidebar drawer, usable forms, no horizontal scroll |
