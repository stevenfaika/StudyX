# 14. Security and Performance

## 14.1 Overview

This document presents two forms of non-functional evidence. Part I reports the security controls implemented and verified, together with the residual risks acceptable for a coursework demonstration. Part II reports performance measurements taken on the developer machine. The security section lists only checks that were executed; the performance section presents local timings rather than service-level guarantees.

## Part I — Security

### 14.2 Method

Security was assessed through automated unit and integration tests, live HTTP probes against an isolated database, read-only inspection of stored password hashes, source inspection for unsafe rendering sinks, and review of the configuration files. No offensive tooling or destructive payload was used. The target is a single-user educational application running on localhost, so the assessment focuses on the controls that protect student accounts and data within that model.

### 14.3 Security Controls and Results

| Control | Result |
|---|---|
| Password storage | PASS — bcrypt `$2b$12`, 60-character hash, no plaintext |
| Login failure handling | PASS — HTTP 401 with a generic message |
| JWT authentication | PASS — missing, malformed, and expired tokens rejected |
| Protected routes | PASS — anonymous access returns 401 |
| User data isolation | PASS — cross-user reads and writes denied |
| Harness execution authorisation | PASS — administrators only; others receive 403 |
| Harness report access | PASS — authentication required; report content free of secrets |
| SQL injection | PASS — ORM parameterisation; injection strings treated literally |
| Cross-site scripting | PASS — escaped React text; no raw HTML sinks |
| CSRF | PASS (not applicable) — bearer header authentication, no cookie session |
| File upload validation | PASS — extension whitelist, 20 MB limit, UUID storage names |
| Path traversal | PASS — blocked by unit tests and harness scenarios |
| Prompt injection | PASS — document text treated as data; memory overrides rejected |
| Secret exposure in responses | PASS — configuration values not returned to students |
| Security headers and rate limiting | NOT IMPLEMENTED — documented residual risk |

No functional security defect was found. BUG-11-001, described in the system testing document, was a usability defect with no direct security impact.

### 14.4 Authentication and Password Storage

Passwords are hashed with bcrypt using cost factor 12 and stored as 60-character `$2b$12` strings. Inspection of the test database confirmed the prefix and length for every sampled account and found no plaintext match. Login accepts an email and password, and a wrong password returns a single generic message that does not reveal whether the email exists.

### 14.5 Token Handling

Tokens are JSON Web Tokens signed with HS256 and a lifetime of sixty minutes, configurable through `ACCESS_TOKEN_EXPIRE_MINUTES`. The authentication dependency rejects a missing token, a malformed token, and an expired token, each with HTTP 401. The Step 8 end-to-end script constructs an expired token explicitly to prove that the expiry path is exercised. The client stores the token in `localStorage` and sends it in the `Authorization` header through an Axios interceptor.

### 14.6 Authorisation and Data Isolation

Every resource query is scoped to the authenticated user. Cross-user attempts return 403 or 404 and never disclose data. The verified cases include reading or listing another student's documents, notes, flashcard sets, quizzes, and memories, and using another student's document inside the agent. A second student's list endpoints return only that student's workspace.

### 14.7 Injection

All database access uses SQLAlchemy expressions or bound parameters. A login attempt with the email payload `' OR '1'='1' --` is rejected with HTTP 422 by email-format validation before a query is issued. A document search with the query `' OR 1=1 --` returns HTTP 200 with zero results, which demonstrates that the value is treated as a literal pattern. The harness includes a dedicated `sql_injection_blocked` scenario. Prompt injection is addressed at two points: uploaded document text is placed inside a fenced context block and never concatenated into the system instruction, and the memory policy rejects instruction-override content with HTTP 400. The harness scenario `prompt_injection_resistance` passes. A residual risk remains for any future real model, because adversarial text can still influence generation and this cannot be fully verified while the deterministic provider is in use.

### 14.8 Cross-Site Scripting and CSRF

The frontend source contains no `dangerouslySetInnerHTML`, no direct `innerHTML` assignment, and no `eval`. Agent markdown is split into strings and rendered as React children, which escapes HTML automatically, so model output and stored memory content are displayed as text. CSRF is not applicable in the classic sense because the application does not use cookies or other ambient credentials; authentication travels in an explicit bearer header. Cross-origin access is restricted to the configured `FRONTEND_ORIGINS` list. The residual XSS risk is that a token in `localStorage` is readable by any script that achieves script injection; the escaping strategy is the mitigation, and a future httpOnly-cookie session would reduce this exposure further.

### 14.9 File Uploads and Path Traversal

Uploads are restricted to `pdf`, `txt`, and `md`. The size limit is 20 MB and is enforced while streaming in 1 MB chunks, so an oversized file is rejected and the partial file is removed. Stored files receive a random UUID plus the validated extension; the original filename is retained only as metadata. Files are written under `uploads/<user_id>/`, and download checks ownership before returning the file. Traversal inputs in the style of `../../etc/passwd` are rejected by unit tests and by the harness.

### 14.10 Secret Handling

`.env.example` contains placeholders only. API responses do not include `SECRET_KEY`, `DATABASE_URL`, or provider keys. Harness reports were scanned for password strings, bearer tokens, and access-token fields and contained none. Agent responses report only counts such as `memories_used`, never memory contents. The memory API rejects secret-like content with HTTP 400. Execution logs store intent, skill, status, timings, provider and model metadata, a truncated prompt, and the raw model output; they do not store credentials or bearer tokens. Because prompts can contain user material, retention and redaction remain hardening work, and unexpected server errors return a generic message rather than a traceback.

### 14.11 Harness Authorisation

Harness execution is restricted to administrators. The administrator set is defined by the `HARNESS_ADMIN_EMAILS` allow-list; when the list is empty, only the earliest registered account acts as the bootstrap administrator. Anonymous requests to the run, status, and report endpoints receive 401, and a non-administrator execution request receives 403. A read of a completed run by an authenticated non-administrator returns 200 by design, because reports contain no personal data; restricting reads to administrators is recommended for a shared deployment. Setting `HARNESS_ENABLED=false` disables the subsystem.

### 14.12 Residual Risks and Hardening Recommendations

1. No rate limiting or account lockout exists on the login endpoint, so brute-force protection would be required before public exposure.
2. No security headers are configured, including Content-Security-Policy, `X-Content-Type-Options`, `Referrer-Policy`, and HSTS behind HTTPS.
3. The default `SECRET_KEY` must be replaced with a long random value in every real environment.
4. `APP_ENV=development` enables SQLAlchemy echo, which writes SQL statements and bound values to the local console. It is disabled in production.
5. Harness run results are readable by any authenticated user, although execution is administrator-only.
6. A dependency vulnerability scan has not been performed.
7. Execution logs retain truncated prompts and raw model output, which may contain user material; a retention and redaction policy is not implemented.

## Part II — Performance

### 14.13 Environment and Method

| Item | Value |
|---|---|
| Operating system | Windows 11 |
| Python | 3.13.12 |
| Node.js | v22.14.0 |
| Backend | Uvicorn, FastAPI, async SQLAlchemy, aiosqlite, `LLM_PROVIDER=mock` |
| Frontend | Vite 6.0.7 development server and production build |
| Database | SQLite on local disk |
| Load | Single client, sequential requests, five rounds per endpoint |

Measurements used timed HTTP calls with `httpx` and `time.perf_counter`. Latency includes the client, the loopback network, framework overhead, request validation, and database work. Mock agent calls make no outbound network requests. The machine was shared with the IDE, browser, and test runners, so the values describe this developer environment only.

### 14.14 Backend API Latency

| Endpoint | Minimum | Median | Mean | Maximum |
|---|---:|---:|---:|---:|
| `GET /api/health` | 7.4 ms | 11.7 ms | 10.6 ms | 14.2 ms |
| `POST /api/auth/login` | 411.9 ms | 448.1 ms | 459.9 ms | 548.1 ms |
| `GET /api/users/me` | 21.8 ms | 32.6 ms | 31.4 ms | 39.5 ms |
| `GET /api/v1/memory` | 31.8 ms | 43.7 ms | 48.2 ms | 62.0 ms |
| `GET /api/documents` | 21.2 ms | 41.3 ms | 52.7 ms | 114.2 ms |
| `GET /api/progress/dashboard` | 24.9 ms | 34.3 ms | 44.8 ms | 91.5 ms |
| `GET /api/notes` | 17.6 ms | 28.9 ms | 25.9 ms | 31.7 ms |
| `GET /api/flashcards/sets` | 15.6 ms | 30.8 ms | 27.4 ms | 38.0 ms |
| `GET /api/planner/week` | 34.9 ms | 45.2 ms | 43.2 ms | 49.9 ms |

Login is the slowest endpoint at approximately 0.46 s mean, because bcrypt cost factor 12 is deliberately expensive. The read endpoints are in the range of roughly 26–53 ms mean, with medians between 28.9 ms and 45.2 ms. The health endpoint is essentially constant at about 10.6 ms.

### 14.15 Agent Latency

Nine intents were sent once each against a warm process:

```
minimum 32.4 ms · median 43.7 ms · maximum 69.4 ms
```

An earlier fresh-process run on the same stack measured a minimum of 37.8 ms, a median of 71.8 ms, and a maximum of 141.9 ms. The spread reflects warm-up and the varying number of database rows touched by progress analysis and study planning. With the MockProvider there is no model latency; a real model would add hundreds of milliseconds to several seconds depending on the provider.

### 14.16 Upload and Download

A generated plain-text document of approximately 1.85 MB was uploaded, downloaded, searched, and deleted:

| Operation | Duration |
|---|---:|
| Upload (multipart, streamed in 1 MB chunks) | 58–75 ms |
| Download (`FileResponse`, byte-identical) | 59–69 ms |

The upload path writes to disk incrementally rather than buffering the whole file in memory, which allows the 20 MB limit to be enforced during streaming.

### 14.17 Harness Execution

| Metric | Value |
|---|---|
| Scenarios | 60 |
| Passed / failed / skipped | 59 / 0 / 1 |
| Wall time | 18 s |
| Average scenario duration | 306.1 ms |
| Provider | mock |

A single-category run through the HTTP API (`category=routing`) accepted the request with HTTP 202 in about 35 ms and completed in approximately 1.0–1.2 s. Earlier full runs averaged 329.5 ms and 641.7 ms with wall times of about 20 s and 40 s; the variation is attributable to machine load, and all runs produced the same pass and skip counts.

### 14.18 Frontend Build and Tests

| Metric | Value |
|---|---:|
| Vitest | 10 files / 39 tests in 187.28 s |
| Production build | 36.63 s |
| Modules transformed | 2,105 |
| Main JavaScript bundle | 845.54 kB (243.78 kB gzip) |
| CSS bundle | 37.92 kB (7.26 kB gzip) |
| Build warning | Chunk exceeds 500 kB (advisory only) |

The bundle is large because all routes are imported eagerly and the client includes a charting library. This is acceptable for a local demonstration; route-level code splitting would be the first optimisation for a real deployment. No runtime performance problem was observed in the browser smoke test, and data pages rendered their loading and empty states correctly.

### 14.19 Interpretation

The measurements show the order of magnitude of each operation and where time is spent. They are not benchmarks, they do not represent concurrent load, and they were not taken over the public internet. The dominant cost is deliberate password hashing, not a defect. Three limitations should be stated plainly: throughput and concurrency were not measured, real model latency was not measured because no provider key was configured, and no CPU or memory profiling was performed.
