# StudyX Performance Test Report (Step 11)

Date: 2026-12-06 (Asia/Shanghai)

> These are measurements from the developer machine, not benchmarks. They show
> the order of magnitude and where time is spent. They must not be presented as
> guaranteed service-level numbers.

## 1. Environment

| Item | Value |
|---|---|
| OS | Windows 11 |
| CPU / RAM | Developer laptop (shared with IDE, browser, and test runners) |
| Python | 3.13.12 |
| Node.js | v22.14.0 |
| Backend | Uvicorn, FastAPI, async SQLAlchemy + aiosqlite, `LLM_PROVIDER=mock` |
| Frontend | Vite 6.0.7 dev server / production build |
| Database | SQLite, local disk (`data/step11_e2e.db`, `data/step11_ui.db`) |
| Load | Single client, sequential requests, 5 rounds per endpoint unless noted |

Method: timed HTTP calls with `httpx` (`time.perf_counter`), plus wall-clock
durations from test/build output. Latency includes client, loopback network,
framework, validation, and database work. Mock agent calls do not make outbound
network requests.

## 2. Backend API latency

5 rounds per endpoint after a first successful request (warm process):

| Endpoint | min | median | mean | max | Status |
|---|---:|---:|---:|---:|---|
| `GET /api/health` | 7.4 ms | 11.7 ms | 10.6 ms | 14.2 ms | 200 |
| `POST /api/auth/login` | 411.9 ms | 448.1 ms | 459.9 ms | 548.1 ms | 200 |
| `GET /api/users/me` | 21.8 ms | 32.6 ms | 31.4 ms | 39.5 ms | 200 |
| `GET /api/v1/memory` | 31.8 ms | 43.7 ms | 48.2 ms | 62.0 ms | 200 |
| `GET /api/documents` | 21.2 ms | 41.3 ms | 52.7 ms | 114.2 ms | 200 |
| `GET /api/progress/dashboard` | 24.9 ms | 34.3 ms | 44.8 ms | 91.5 ms | 200 |
| `GET /api/notes` | 17.6 ms | 28.9 ms | 25.9 ms | 31.7 ms | 200 |
| `GET /api/flashcards/sets` | 15.6 ms | 30.8 ms | 27.4 ms | 38.0 ms | 200 |
| `GET /api/planner/week` | 34.9 ms | 45.2 ms | 43.2 ms | 49.9 ms | 200 |

Observations:

- **Login is the slowest endpoint (~0.45 s)** because bcrypt cost factor 12 is
  intentionally expensive. This is the expected trade-off for password
  security, not a defect.
- Simple reads are in the 10–50 ms range on local SQLite.
- The first calls in a fresh process are visibly slower (JIT/import/cache
  warm-up); the table above reflects warm measurements.

## 3. Agent execution latency

9 different intents, one request each, warm process:

```
min 32.4 ms · median 43.7 ms · max 69.4 ms
```

A separate earlier run on the same stack (fresh process) measured:

```
min 37.8 ms · median 71.8 ms · max 141.9 ms
```

The spread is due to warm-up and which skill runs (progress analysis and study
planning touch more database rows than general questions). With MockProvider
there is no model latency; a real LLM would add hundreds of milliseconds to
seconds.

## 4. Large document handling

A generated 1,850,000-byte (≈1.85 MB) plain-text document was uploaded,
downloaded, searched, and deleted:

| Operation | Duration |
|---|---:|
| Upload (multipart, 20 MB limit, streamed in 1 MB chunks) | 58–75 ms |
| Download (`FileResponse`, byte-identical) | 59–69 ms |
| Search by filename | included in the list endpoint timings |
| Delete | not separately timed; completed within the same run |

The upload path writes directly to disk and does not buffer the entire file in
memory, so the 20 MB limit can be enforced during streaming.

## 5. Harness execution

Final full suite (`python -m app.harness.runner --suite all`, run
`harness-20261205T163802Z-468`):

| Metric | Value |
|---|---|
| Scenarios | 60 |
| Passed / failed / skipped | 59 / 0 / 1 |
| Wall time (report timestamps) | 18 s |
| Average scenario duration | 306.1 ms |
| Provider | mock |

Category timings are dominated by scenarios that create users, upload
documents, and run the orchestrator against a fresh temporary SQLite database.

Earlier runs on the same machine: 329.5 ms average (20 s wall time) and
641.7 ms average (~40 s wall time). The differences are machine load, not code
changes; all runs produced the same pass/skip counts.

Single-category run through the HTTP API (`category=routing`):

```
POST /run → 202 in ~35 ms
GET /runs/{id} until completed → 1.04–1.16 s total
```

## 6. Frontend

| Metric | Value |
|---|---|
| Vitest suite | 10 files / 39 tests in 187.28 s |
| Production build (`tsc --noEmit && vite build`) | 36.63 s |
| Modules transformed | 2105 |
| Main JS bundle | 845.54 kB (243.78 kB gzip) |
| CSS bundle | 37.92 kB (7.26 kB gzip) |
| Build warnings | Chunk > 500 kB advisory only |

The frontend is a single-page application with Recharts, an icon library, and
all pages eagerly imported. The 845 kB bundle is acceptable for a coursework
demo on localhost; route-level code splitting would be the first optimisation
for a real deployment. No runtime performance problem was observed in the live
browser smoke test; page transitions were immediate and data pages rendered
loading/empty states correctly.

## 7. Database behaviour

- SQLite with `aiosqlite`; async sessions per request.
- List endpoints use `COUNT(*)` plus a paged `SELECT`; indexes exist on
  `user_id` columns and memory lookup indexes added in Step 9.
- The progress dashboard aggregates quiz results and topic mastery in a handful
  of queries; measured 25–92 ms with test-sized data.
- No N+1 query pattern was observed in the exercised endpoints. Document
  chunks are loaded with `selectinload` only when a single document is fetched.
- The in-memory harness run store is bounded by design and does not hit the
  database for status polling; completed reports are persisted as files.

## 8. Inefficiencies and bottlenecks observed

1. **Login cost** — bcrypt cost 12 is deliberate; do not lower it to speed up
   the demo.
2. **Dashboard composition** — the frontend issues 8 parallel requests to build
   the dashboard overview. They run concurrently, but a future backend
   aggregate endpoint could reduce overhead.
3. **Bundle size** — all routes are imported eagerly; code splitting would
   reduce first load.
4. **SQLAlchemy echo in development** logs every SQL statement; useful for
   debugging but adds console I/O and log volume. It is off in production.
5. **Harness runs** create a fresh SQLite file per run; this is intentional
   isolation, not a bottleneck at this scale.

## 9. What was not measured

- Concurrent users or throughput (no load generator was used).
- Real LLM latency (no API key configured).
- Network latency over the internet (all calls were loopback).
- Memory/CPU profiling of Python processes.
- Mobile device rendering performance.

These are listed as limitations in the final QA report rather than estimated.
