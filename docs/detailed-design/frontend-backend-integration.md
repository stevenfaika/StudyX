# Frontend ↔ Backend Integration — Step 8

This document records how the React SPA in `frontend/` talks to the FastAPI
service in `backend/`: configuration, CORS, authentication, the full endpoint
mapping, the fixes made during Step 8, and the remaining gaps.

All statements below were verified against a running backend on 2026-12-03
(see `docs/testing/integration-test-results.md`).

---

## 1. Environment configuration

### Backend (`backend/.env`)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/studyx.db` | SQLAlchemy async URL. Point at a separate file for test runs. |
| `SECRET_KEY` | `change-me-in-production` | JWT signing key. Must be a long random string outside demos. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime; expired tokens return 401. |
| `FRONTEND_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | **New in Step 8.** Comma-separated CORS allow-list. `*` is supported for local experiments only and disables credentialed CORS. |
| `MAX_UPLOAD_MB` | `20` | Enforced in the upload service (HTTP 400 above the limit). |
| `ALLOWED_EXTENSIONS` | `pdf,txt,md` | Enforced both by extension and stored MIME type. |
| `LLM_PROVIDER` | `mock` | `mock` keeps tests deterministic; `openai` uses a real model. |

`FRONTEND_ORIGINS` is parsed once in `app/core/config.py`
(`frontend_origins_list`) and consumed by `CORSMiddleware` in `app/main.py`.

### Frontend (`frontend/.env.local`)

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Single source of the backend origin. Used only by `src/services/api.ts`. |

No other module hard-codes a backend URL.

---

## 2. Axios layer

`frontend/src/services/api.ts`

- One shared `axios.create` instance: `baseURL`, `Accept: application/json`,
  `timeout: 30_000` (30 s). Long AI calls override `timeout` per request
  (agent chat uses 180 s).
- Request interceptor reads the bearer token from `localStorage`
  (`studyx.auth.token`) and sets `Authorization: Bearer <token>`.
- Response interceptor:
  - `401` **and a token was attached** → clear token, dispatch
    `studyx:unauthorized`; `AuthContext` navigates to `/login`.
  - A `401` during login (no token yet) is *not* treated as session expiry —
    the form shows "Invalid email or password".
  - `403` → surfaces the backend message (ownership violation).
  - Network/timeout errors → human-readable message from `extractApiMessage`.
- Error parsing handles FastAPI `{detail: string}`, `{detail: [{msg, loc}]}`
  validation arrays, `{error_code}` envelopes, and plain network failures.

Services map 1:1 to backend routers and share one error/typing convention:

| Service | Endpoints |
|---|---|
| `auth.service.ts` | `POST /api/auth/register`, `POST /api/auth/login`, `GET/PUT /api/users/me` |
| `agent.service.ts` | `POST /api/v1/agent/chat`, `GET /api/v1/agent/skills` |
| `documents.service.ts` | `GET/POST /api/documents`, `GET /{id}/file`, `DELETE /{id}` |
| `notes.service.ts` | `GET /api/notes`, `GET/PUT/DELETE /api/notes/{id}` |
| `flashcards.service.ts` | `GET /sets`, `GET /sets/{id}`, `GET /due`, `POST /{id}/review`, `PATCH /{id}`, `DELETE /{id}`, `DELETE /sets/{id}` |
| `quizzes.service.ts` | `GET /api/quizzes`, `GET /{id}`, `POST /{id}/attempt`, `GET /attempts` |
| `planner.service.ts` | `GET /today`, `GET /week`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}` |
| `progress.service.ts` | `GET /api/progress/topics`, `GET /api/progress/dashboard` |
| `dashboard.service.ts` | Aggregates 8 reads with `Promise.allSettled`, returns partial data + `errors[]` |

---

## 3. CORS and preflight

`app/main.py`:

```python
frontend_origins = settings.frontend_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials="*" not in frontend_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    expose_headers=["Content-Disposition"],
    max_age=600,
)
```

- Explicit origins only; wildcard is rejected for credential use.
- `Content-Type` and `Authorization` are allowed, so both JSON and
  `multipart/form-data` uploads pass preflight.
- `Content-Disposition` is exposed so the SPA can read the download filename.
- Verified: `OPTIONS /api/v1/agent/chat` with `Origin: http://localhost:5173`
  returns `access-control-allow-origin: http://localhost:5173`.

---

## 4. Authentication flow

1. **Register** → `POST /api/auth/register` returns `{access_token, token_type, user}`.
2. Token stored in `localStorage` under `studyx.auth.token` (documented trade-off:
   any XSS can read it; no refresh token exists, so sessions last
   `ACCESS_TOKEN_EXPIRE_MINUTES`). Credentials are never stored.
3. **Bootstrap** → `AuthContext` calls `GET /api/users/me`; on 401 it clears the
   token and shows the login page.
4. **Requests** → bearer interceptor.
5. **Logout** → token removed locally; the API is stateless, so no server call.
6. **Expiry** → any 401 clears the token and redirects; the next login restores access.
7. **Identity** → `get_current_user` derives `user_id` from the JWT subject.
   The frontend never sends a `user_id`; query/body ownership is enforced
   server-side per record.

---

## 5. AI Study Assistant

`POST /api/v1/agent/chat` with `{message, options?, conversation_id?}`.

Response consumed by the UI:

```ts
{
  success: boolean;
  request_id: string;
  intent: string;              // e.g. "tutor_question"
  selected_skill: string;      // e.g. "general_question"
  provider: string;            // "mock" | "openai"
  response: string;            // markdown-rendered
  tools_used: string[];        // shown as badges when non-empty
  execution_time_ms: number;
  status: string;
  warnings: string[];          // e.g. deterministic-fallback notice
}
```

- Empty/whitespace messages are rejected client-side before any request.
- The user ID is never sent; the backend resolves it from the token.
- Failed requests render an error bubble with a **Retry** action that re-sends
  the same message.
- `warnings` and `provider` are displayed verbatim; the UI never fabricates an
  AI answer. When `provider === "mock"` the fallback notice is shown.

---

## 6. Feature-by-feature integration map

| Feature | Frontend call | Backend | Notes |
|---|---|---|---|
| Login | `POST /api/auth/login` | `routers/auth.py` | 401 shown inline |
| Register | `POST /api/auth/register` | `routers/auth.py` | 409 email conflict shown |
| Profile | `GET/PUT /api/users/me` | `routers/users.py` | Settings page |
| Dashboard | 8 parallel reads | multiple routers | Partial failures → warning banner |
| Assistant | `POST /api/v1/agent/chat` | `routers/agent_chat.py` | 180 s timeout |
| Homework | `POST /api/v1/agent/chat` (`hint_only`, optional `document_query`/`use_web`) | HomeworkHelperSkill | Not persisted; no fake session ID |
| Notes generate | `POST /api/v1/agent/chat` (`source_text` or `document_id`, `topic`, `title`) | AINotesSkill | Persists a Note row |
| Notes CRUD | `GET /api/notes`, `PUT/DELETE /api/notes/{id}` | `routers/resources.py` | List, open, edit title/content, delete |
| Flashcards generate | `POST /api/v1/agent/chat` (`source_text`, `count`, `difficulty`) | FlashcardSkill | Persists set + cards |
| Flashcard sets | `GET /api/flashcards/sets`, `/sets/{id}` | `routers/resources.py` | **Fixed:** eager-load `flashcards` to avoid `MissingGreenlet` 500 |
| Card review | `POST /api/flashcards/{id}/review` | FlashcardService | Updates SRS box/date |
| Card edit/delete | `PATCH /api/flashcards/{id}`, `DELETE /api/flashcards/{id}` | **Added in Step 8** | Ownership checked (404 otherwise) |
| Quiz generate | `POST /api/v1/agent/chat` (`question_types`, `count`, `difficulty`) | TestPrepSkill | Persists quiz + questions |
| Quiz take | `GET /api/quizzes/{id}`, `POST /{id}/attempt` | `routers/resources.py` | Server-side grading, attempt saved |
| Quiz history | `GET /api/quizzes/attempts` | QuizService | Paginated |
| Planner create | `POST /api/v1/agent/chat` (`subjects`, `deadline`, `daily_hours`, `difficulty`, `goal`) | StudyPlannerSkill | Writes plan + daily tasks |
| Planner read | `GET /api/planner/today`, `/week` | PlannerService | Grouped by date |
| Task status | `PATCH /api/planner/tasks/{id}` | PlannerService | `pending` / `completed` |
| Task delete | `DELETE /api/planner/tasks/{id}` | **Added in Step 8** | Ownership checked |
| Progress | `GET /api/progress/topics`, `/dashboard` | ProgressService | Charts built from returned rows only |
| Documents list | `GET /api/documents?course_tag&q&page` | DocumentService | **`q` added in Step 8** |
| Document upload | `POST /api/documents` (multipart `file` + `course_tag`) | DocumentService | Client & server enforce 20 MB and pdf/txt/md |
| Document download | `GET /api/documents/{id}/file` | FileResponse | Bearer-authenticated blob download |
| Document delete | `DELETE /api/documents/{id}` | DocumentService | Ownership enforced |

---

## 7. Fixes made during Step 8

1. **`GET /api/flashcards/sets` returned 500** — `len(s.flashcards)` triggered
   lazy loading outside the async greenlet (`MissingGreenlet`). The repository
   now eager-loads cards with `selectinload`. This was a real integration bug
   that the frontend had been masking with an empty state.
2. **Flashcard edit/delete did not exist** — added
   `PATCH /api/flashcards/{card_id}` and `DELETE /api/flashcards/{card_id}`
   with a `FlashcardUpdateRequest` schema and ownership checks.
3. **Planner task deletion did not exist** — added
   `DELETE /api/planner/tasks/{task_id}`.
4. **Document keyword search was client-side only** — added `q` to
   `GET /api/documents`, filtering `filename`, `course_tag`, `topic_tags`
   server-side.
5. **CORS was `allow_origins=["*"]` with credentials** — replaced with an
   env-driven explicit allow-list.
6. **`401` on the login request wrongly emitted a session-expired event** —
   the interceptor now only expires a session when a token was actually sent.
7. **Upload set `Content-Type: multipart/form-data` manually**, which strips the
   boundary; removed so the browser/axios sets it correctly.
8. **Agent calls inherited a 60 s timeout** — now 30 s global / 180 s for chat.
9. **Dashboard fetch raced on unmount** — unchanged behaviour, covered by tests.

---

## 8. Known limitations

| Limitation | Effect | Mitigation |
|---|---|---|
| Bearer token in `localStorage` | Readable by any successful XSS | No third-party scripts; document the trade-off; no refresh token exists |
| `LLM_PROVIDER=mock` by default | Responses are deterministic, not AI-authored | UI displays `provider` + warnings verbatim |
| Planner tasks cannot have titles/durations edited | Only status + delete | UI shows only supported controls |
| `total_flashcards_studied` is the current due count | Label is descriptive, not cumulative | Displayed as "cards due" |
| `retention_rate` is average mastery | Not a true retention curve | Labelled "average mastery" |
| Agent response has no `conversation_id` | History lives in browser memory only | Documented; server-side persistence is a future step |
| Single 819 kB JS chunk | Slower first load | Recharts + router bundled; code-splitting not yet applied |
| Static hosting needs a rewrite rule | Direct hits on `/dashboard` etc. return 404 from a plain file server (client-side routing only works after loading `/`) | Use `npm run dev`, or configure SPA fallback on the host |
| No email verification / password reset | Demo accounts only | Out of scope for coursework |

---

## 9. Running both applications

```bash
# Terminal 1 — backend
cd backend
copy .env.example .env
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
copy .env.example .env.local      # VITE_API_BASE_URL=http://localhost:8000
npm install
npm run dev                       # http://localhost:5173
```

If `FRONTEND_ORIGINS` does not contain the Vite origin, browser requests fail
preflight with a CORS error; change the env variable and restart the backend.

## 10. Integration test harness

`backend/tests/e2e_step8.py` drives the real HTTP API (no mocks) through the
whole student journey and negative cases. It is intentionally not named
`test_*.py` so pytest does not collect it:

```bash
cd backend
$env:DATABASE_URL='sqlite+aiosqlite:///./data/step8_e2e.db'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8124
# second terminal
$env:STUDYX_E2E_BASE_URL='http://127.0.0.1:8124'
python tests/e2e_step8.py
```
