# 16. Installation and Deployment

## 16.1 Overview

StudyX is a two-process application. A FastAPI backend serves the JSON API, the agent pipeline, the harness, and uploaded files. A React single-page client is served by the Vite development server during development. The database is SQLite, created automatically on first startup. No external database server, message broker, or cache is required. This chapter gives the exact commands used during development, the configuration values that matter, the addresses to verify, and the changes required before exposing the application beyond a local demonstration.

## 16.2 Prerequisites

| Requirement | Minimum | Notes |
|---|---|---|
| Python | 3.11 or newer | 3.13.12 was used for final testing |
| Node.js | 18 or newer | v22.14.0 was used for final testing |
| npm | Bundled with Node.js | Used for dependencies and scripts |
| Operating system | Windows, macOS, or Linux | Commands below show PowerShell and generic forms |
| Disk space | A few hundred megabytes | Dependencies plus the SQLite file and uploads |
| Network | Required for dependency installation | Not required at runtime in mock mode |

## 16.3 Repository Layout

```
StudyX/
├── backend/
│   ├── app/                 FastAPI application, agent, harness
│   ├── tests/               pytest suites and live end-to-end scripts
│   ├── data/                SQLite database files created at runtime
│   ├── uploads/             Per-user uploaded documents
│   ├── reports/             Harness and test evidence output
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/                 React pages, components, services
│   ├── package.json
│   └── .env.example
└── docs/                    Requirements, design, testing, final submission
```

## 16.4 Backend Installation

From the repository root, change into the backend directory and create the environment file. On Windows PowerShell:

```powershell
cd backend
copy .env.example .env
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

On macOS or Linux, and in a POSIX shell:

```bash
cd backend
cp .env.example .env
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

A virtual environment is recommended when the machine has multiple Python installations:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# POSIX:   source .venv/bin/activate
pip install -r requirements.txt
```

Before starting the server, open `.env` and replace `SECRET_KEY` with a long random value. The example file shows a command that generates one:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## 16.5 Frontend Installation

In a second terminal, from the repository root:

```powershell
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

On macOS or Linux, use `cp` instead of `copy`. The development server prints its address, normally `http://localhost:5173`. `.env.local` contains one required value, which must not end with a slash:

```
VITE_API_BASE_URL=http://localhost:8000
```

## 16.6 Backend Configuration

The defaults in `.env.example` are sufficient for local development in mock mode. The settings that materially change behaviour are listed below.

| Key | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Enables SQL echo and verbose logging; set to `production` to disable |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Bind address and port |
| `FRONTEND_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated CORS allow-list |
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/studyx.db` | Async SQLite connection string |
| `SECRET_KEY` | Placeholder | JWT signing key; must be replaced |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `MAX_UPLOAD_SIZE_MB` | `20` | Upload size ceiling |
| `ALLOWED_UPLOAD_EXTENSIONS` | `pdf,txt,md` | Accepted file types |
| `LLM_PROVIDER` | `mock` | `mock` or `openai_compatible` |
| `LLM_API_KEY` | Empty | Required only for a real provider |
| `LLM_API_BASE` | `https://api.openai.com/v1` | OpenAI-compatible base URL |
| `WEB_SEARCH_PROVIDER` | `none` | `none` or `tavily` |
| `WEB_SEARCH_API_KEY` | Empty | Required only when search is enabled |
| `DAILY_STUDY_HOURS_DEFAULT` | `3` | Default planner budget |
| `HARNESS_ENABLED` | `true` | Set to `false` to disable the harness |
| `HARNESS_ADMIN_EMAILS` | Empty | Administrator allow-list for harness execution |

To use a real model, set `LLM_PROVIDER=openai_compatible`, provide `LLM_API_KEY` and, if needed, `LLM_API_BASE`. Never commit a real key. To enable web search, set `WEB_SEARCH_PROVIDER=tavily` and provide `WEB_SEARCH_API_KEY`. To designate a harness administrator explicitly, set a comma-separated list such as `HARNESS_ADMIN_EMAILS=presenter@example.edu`. When the list is empty, the earliest registered account becomes the bootstrap administrator, which preserves the demonstration flow without granting administrator rights to every registration.

## 16.7 Database Initialization

No manual schema step is required. On startup the backend creates the `data/` directory if necessary, opens the SQLite file named in `DATABASE_URL`, and creates any missing tables and indexes. The schema contains 16 tables, including users, profiles, documents, document chunks, notes, flashcard sets, flashcards, quizzes, questions, attempts, study plans, tasks, homework sessions, learning progress, agent memories, and execution logs. Because initialization is idempotent, restarting the server does not erase data. To start from a clean state, stop the server, delete `backend/data/studyx.db`, and start it again. Uploaded files live under `backend/uploads/<user_id>/` and should be removed together with the database if a full reset is intended.

## 16.8 Running and Verifying

Start the backend first, then the frontend. Verify the following addresses.

| Address | Expected result |
|---|---|
| `http://localhost:8000/api/health` | JSON health response with HTTP 200 |
| `http://localhost:8000/docs` | Interactive Swagger UI |
| `http://localhost:8000/openapi.json` | OpenAPI document |
| `http://localhost:5173` | Registration or login screen |

If the frontend starts on a different port, add that exact origin to `FRONTEND_ORIGINS` and restart the backend. A mismatch between `localhost` and `127.0.0.1` counts as a different origin.

## 16.9 Harness Commands

The harness can be run from the command line without the web interface, from the `backend` directory:

```bash
python -m app.harness.runner --suite all
python -m app.harness.runner --category security
python -m app.harness.runner --scenario calculator_safe_expression
```

Each run creates an isolated temporary database, executes the selected scenarios, and writes JSON and Markdown reports to `backend/reports/harness/`. The same operations are available through the authenticated API and through the `/harness` page for an administrator.

## 16.10 Troubleshooting

| Symptom | Cause and resolution |
|---|---|
| Port already in use | Change the backend port with `--port 8001` and update `VITE_API_BASE_URL`; for the frontend, run `npm run dev -- --port 5174` and add the new origin to `FRONTEND_ORIGINS` |
| Cross-origin request blocked | The browser origin must appear exactly in `FRONTEND_ORIGINS`; restart the backend after editing `.env`, since settings are read at startup, and do not combine a wildcard with credentials |
| Port 5173 returns an unexpected page | An unrelated listener may occupy the port; in one test environment `[::1]:5173` returned 404, so start Vite explicitly and use the printed address |
| Web search reports unavailable | This is the default; set `WEB_SEARCH_PROVIDER=tavily` and provide a key, or accept the honest message, which the harness records as a skip |
| No LLM key configured | This is expected; the mock provider runs without a network, and generation that genuinely requires a model asks for pasted material instead of fabricating an answer |
| Upload rejected | Only PDF, plain text, and Markdown files up to 20 MB are accepted; renaming an unsupported file does not bypass the extension whitelist |
| Scanned PDF has no text | OCR is not implemented; the document is accepted, but extraction reports that no extractable text was found |
| Database appears locked | SQLite allows a single writer; stop duplicate backend processes and retry, which is adequate for the single-user demonstration model |

## 16.11 Production Notes

The current configuration is intended for a local, single-user demonstration. Before any wider deployment, the following changes are necessary.

1. Replace `SECRET_KEY` with a long random value and keep it out of version control. Never commit `.env`.
2. Set `APP_ENV=production` so that SQLAlchemy echo is disabled and logging is reduced to warnings.
3. Terminate TLS at a reverse proxy and serve the API and client over HTTPS. The application does not enforce HTTPS itself.
4. Configure `FRONTEND_ORIGINS` with the real production origin only.
5. Set `HARNESS_ADMIN_EMAILS` to the responsible account and consider disabling the harness with `HARNESS_ENABLED=false` if it is not needed.
6. Back up the SQLite database and the uploads directory together. A consistent backup is the pair `backend/data/studyx.db` and `backend/uploads/`.
7. Add rate limiting, account lockout, and security headers as described in the security chapter; these are not implemented.
8. Run a dependency vulnerability scan and review the pinned versions before exposure.
9. If concurrent use is expected, migrate from SQLite to a server database and run the API behind a process manager with multiple workers.

To reset the application, stop both terminals with `Ctrl+C`, delete `backend/data/studyx.db` and the per-user directories under `backend/uploads/`, then restart the backend; the schema and an empty workspace are recreated automatically. The database and uploaded files otherwise remain on disk between runs.
