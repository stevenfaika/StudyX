# StudyX Frontend — Detailed Design (Step 7)

## 1. Purpose and scope

This document describes the React + TypeScript single-page application that sits in
front of the StudyX FastAPI backend built in Steps 3–6. The frontend is a thin,
typed client: it renders data from real endpoints, calls the real agent at
`POST /api/v1/agent/chat`, and never fabricates AI answers, statistics, or
backend capabilities.

Key rule: **generation is done by the agent, persistence is read back through
REST.** The legacy `POST /api/notes/generate`, `/api/flashcards/generate`,
`/api/quizzes/generate`, and `POST /api/homework` endpoints are still Step-3
deterministic stubs, so the UI does not use them for content generation.

## 2. Technology stack

| Concern | Choice |
|---|---|
| UI framework | React 18.3 |
| Language | TypeScript 5.7 (strict) |
| Build tool | Vite 6 |
| Styling | Tailwind CSS 3.4 + custom design tokens |
| Routing | React Router 6 (BrowserRouter) |
| Icons | Lucide React |
| Charts | Recharts 2.15 |
| HTTP | Axios with request/response interceptors |
| Forms | React Hook Form |
| Tests | Vitest 2 + React Testing Library + jsdom |

## 3. Folder structure

```
frontend/
├── public/
│   └── favicon.svg
├── src/
│   ├── assets/                     # (reserved — brand assets live inline as SVG/icons)
│   ├── components/
│   │   ├── layout/                 # Avatar, ProtectedRoute, Sidebar, Topbar
│   │   └── ui/                     # Button, Card, Field/Input/Select/Textarea, Badge,
│   │                               # Alert, Modal, Tabs, Pagination, ProgressBar,
│   │                               # StatCard, EmptyState, ErrorState, Spinner/Skeleton,
│   │                               # PageHeader, MarkdownText
│   ├── context/
│   │   ├── AuthContext.tsx         # token restore, login/register/logout, 401 listener
│   │   └── ToastContext.tsx        # transient success/error notifications
│   ├── features/
│   │   ├── agent/                  # AgentMeta, AgentResultCard
│   │   ├── documents/              # UploadDocumentModal
│   │   ├── flashcards/             # FlashcardViewer
│   │   └── quizzes/                # QuizRunner
│   ├── hooks/
│   │   └── useAsync.ts             # loading / error / reload data hook
│   ├── layouts/
│   │   └── AppLayout.tsx           # sidebar + topbar + <Outlet/>
│   ├── pages/                      # 11 routed pages + LoginPage + NotFoundPage
│   ├── services/                   # api.ts + one module per backend domain
│   ├── styles/
│   │   └── index.css               # Tailwind layers and small utilities
│   ├── test/                       # setup, utils, fixtures, 8 test files
│   ├── types/
│   │   └── index.ts                # all API contracts
│   ├── utils/                      # cn, errors, format, navigation, storage
│   ├── App.tsx                     # providers + route table
│   ├── main.tsx                    # ReactDOM root + BrowserRouter
│   └── vite-env.d.ts
├── .env.example
├── index.html
├── package.json
├── postcss.config.js
├── tailwind.config.js
├── tsconfig.json
├── vite.config.ts
└── README (root) → frontend section
```

## 4. Routing and access control

| Path | Page | Access |
|---|---|---|
| `/login`, `/register` | `LoginPage` (shared form, mode prop) | public; authenticated users are redirected |
| `/` | redirect → `/dashboard` | authenticated |
| `/dashboard` | `DashboardPage` | authenticated |
| `/assistant` | `AssistantPage` | authenticated |
| `/homework` | `HomeworkPage` | authenticated |
| `/notes` | `NotesPage` | authenticated |
| `/flashcards` | `FlashcardsPage` | authenticated |
| `/test-prep` | `TestPrepPage` | authenticated |
| `/planner` | `PlannerPage` | authenticated |
| `/progress` | `ProgressPage` | authenticated |
| `/documents` | `DocumentsPage` | authenticated |
| `/settings` | `SettingsPage` | authenticated |
| `*` (inside layout) | `NotFoundPage` | authenticated |

`ProtectedRoute` renders a full-page spinner while the stored token is being
validated, redirects to `/login` (preserving the intended path in router state)
when no profile is available, and otherwise renders the `AppLayout` outlet.

## 5. Authentication and session handling

- Token key: `localStorage["studyx.auth.token"]` (only a JWT is stored; no
  secrets or refresh tokens).
- On boot, `AuthProvider` calls `GET /api/users/me` when a token exists.
  Failure clears the token and returns to the login screen.
- `services/api.ts` attaches `Authorization: Bearer <token>` to every request.
- A response interceptor clears the token and dispatches
  `studyx:unauthorized` on any `401`; `AuthProvider` listens and navigates to
  `/login`.
- `403` responses surface the backend `detail` (or a permissions message);
  no automatic retry.
- Logout (sidebar, profile menu, settings, or 401 event) clears the token,
  drops the in-memory profile, and replaces history with `/login`.
- Registration/login errors are rendered inline via `Alert`; tokens are only
  saved after a successful auth response, and the profile must load before the
  app considers the session established.

## 6. Service layer and endpoint map

All services import the single Axios instance from `services/api.ts`; the base
URL comes from `VITE_API_BASE_URL` (default `http://localhost:8000`).

| Service | Function | Endpoint | Used by |
|---|---|---|---|
| `auth.service` | login / register | `POST /api/auth/login`, `/api/auth/register` | Login page |
| | getProfile / updateProfile | `GET/PUT /api/users/me` | Auth bootstrap, Settings |
| `agent.service` | chat | `POST /api/v1/agent/chat` | Assistant, Homework, Notes, Flashcards, Test Prep, Planner, Progress |
| | listSkills | `GET /api/v1/agent/skills` | Settings |
| `documents.service` | list / get / upload / delete | `/api/documents` | Documents, Notes, Flashcards, Test Prep |
| | download | `GET /api/documents/{id}/file` (blob) | Documents |
| `notes.service` | list / get / update / delete | `/api/notes` | Notes, Dashboard |
| `flashcards.service` | listSets / getSet / listDue / review / removeSet | `/api/flashcards/...` | Flashcards, Dashboard, Progress |
| `quizzes.service` | list / get / submitAttempt / listAttempts | `/api/quizzes/...` | Test Prep, Progress, Dashboard |
| `planner.service` | today / week / updateTaskStatus | `/api/planner/...` | Planner, Topbar, Dashboard, Progress |
| `progress.service` | dashboard / topics | `/api/progress/...` | Progress, Dashboard |
| `homework.service` | list sessions | `GET /api/homework` | (available; answers use the agent) |
| `dashboard.service` | getOverview | composes the six read endpoints above with `Promise.allSettled` | Dashboard |

### Agent option payloads actually sent

| Page | Message hint | `options` sent |
|---|---|---|
| Assistant | user text | `{}` |
| Homework | `Homework help request — Subject … Difficulty …` + problem | `hint_only`, optional `document_query`, optional `use_web`+`web_query` |
| Notes | `Generate study notes about …` | `source_text` or `document_id`, `topic`, `title` |
| Flashcards | `Create flashcards about …` | `source_text`/`document_id`, `topic`, `title`, `count`, `difficulty` |
| Test Prep | `Create a practice test on …` | `source_text`/`document_id`, `topic`, `title`, `count`, `difficulty`, `question_types` |
| Planner | `Create a study plan for … deadline …` | `subjects[]`, `deadline`, `daily_hours`, `difficulty`, `goal` |
| Progress | `Analyze my progress and recommend what I should study next.` | `{}` |

The `AgentChatResponse` (`intent`, `selected_skill`, `provider`,
`tools_used`, `execution_time_ms`, `status`, `warnings`) is rendered under every
AI answer. A `provider === "mock"` response is explicitly labelled as
deterministic, not a real LLM completion.

## 7. Page behaviour summary

- **Dashboard** — greeting, daily summary, five stat cards, weekly
  task/quiz-activity bar chart (derived from real planner days and attempt
  timestamps), pending tasks, recent activity (notes/documents/attempts),
  quick actions. Missing panels degrade to a warning; a fully empty account
  shows an explicit “workspace is empty” state.
- **AI Study Assistant** — message log, suggested prompts, send/Enter,
  typing indicator, error bubble + retry, clear conversation, per-message
  intent/skill/provider/tools/time/warnings.
- **Homework Helper** — problem, subject and difficulty (sent as message
  context), step-by-step and hints-only toggles, optional document query and
  web search; answer card plus metadata.
- **AI Notes** — paste text or select an owned document, optional topic/title,
  generate, view agent output, then browse/search saved notes, open, edit
  (PUT), or delete.
- **Flashcards** — set library, generation modal, study view with flip,
  previous/next, shuffle, progress, “I knew this” / “Needs review” (posts to the
  SRS review endpoint), delete set.
- **Test Preparation** — quiz library, generation modal (MCQ / true-false /
  short answer), quiz runner that requires all answers, server-side grading,
  score, per-question correct answer and explainer, retake, and attempt history.
- **Study Planner** — week grid and today list, plan generation, completion /
  skip / reopen via `PATCH /api/planner/tasks/{id}`, week progress.
- **Progress Analysis** — average score, average mastery, completed tasks,
  cards due; recent-score line chart; weekly activity chart; topic mastery bar
  chart; strong/developing/weak topic groups; AI recommendations; explicit
  insufficient-data messaging.
- **My Documents** — upload modal (pdf/txt/md, 20 MB limit, progress bar),
  course-tag server filter, keyword search over the loaded page, metadata
  modal, authenticated download, delete.
- **Settings** — profile summary, editable display name / daily hours /
  academic level (PUT), theme status, app/API information, real agent skill
  list, logout confirmation.

## 8. Data-integrity decisions

1. **No invented statistics.** Every number comes from an API response or is
   counted directly from returned rows (e.g. total cards = sum of `card_count`).
2. `progress.dashboard.total_flashcards_studied` is displayed as **“Flashcards
   due today”** because the backend computes it from the due-card query.
3. `retention_rate` is labelled **“Average mastery”** because the backend
   currently returns the average topic mastery.
4. Quiz detail includes answer keys; the runner never renders
   `correct_answer`/`explainer` until the attempt response returns.
5. Dashboard failures are collected per source; partial data is shown with a
   non-blocking warning instead of hiding everything.

## 9. Backend gaps documented (not faked)

| Gap | UI behaviour |
|---|---|
| No edit/delete endpoint for planner tasks (`PATCH` status only) | No edit/delete buttons; an info alert explains the limitation |
| No full-text document search endpoint | Keyword search filters the current page; course tag is server-filtered; disclosed in the UI |
| `POST /api/notes/generate`, `/api/flashcards/generate`, `/api/quizzes/generate`, `POST /api/homework` are Step-3 stubs | Not used for generation; the agent is used instead |
| `AgentChatResponse` does not return `conversation_id` | The client generates a UUID and reuses it within the session |
| No theme preference in the backend | Only the light theme is offered; dark mode is marked “Not implemented” |
| Mock LLM provider is the default | Provider badge + explicit warning; no deception |
| No OCR for scanned PDFs | Document row shows “No text extracted” |

## 10. Configuration

```bash
cd frontend
copy .env.example .env.local
# VITE_API_BASE_URL=http://localhost:8000
npm install
npm run dev      # http://localhost:5173
npm test         # vitest run
npm run build    # tsc --noEmit && vite build
```

## 11. Request flow

```mermaid
flowchart LR
  UI[React page] -->|service call| AX[Axios instance]
  AX -->|Bearer token| BE[FastAPI]
  BE -->|{detail,error_code}| AX
  AX -->|extractApiMessage| UI
  UI -->|agent page| AG[POST /api/v1/agent/chat]
  AG --> OR[Agent Orchestrator]
  OR --> SK[Skill]
  SK --> TL[Tools]
  SK --> DB[(SQLite)]
  UI -->|list/refresh| REST[REST list endpoints]
  REST --> DB
```
