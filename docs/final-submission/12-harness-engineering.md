# 12. Harness Engineering

## 12.1 Purpose and Design Rules

The harness proves, automatically and reproducibly, that the real StudyX agent, skills,
tools, memory services, authentication and API routes behave as designed. It executes
production code, not a mock of that code.

1. **Never fabricate a result.** A scenario passes only when real code returns the
   expected value. An unavailable dependency is recorded as skipped, not passed.
2. **Never touch student data.** Each run creates a temporary SQLite database and
   synthetic users; the application database is never opened.

## 12.2 Package Architecture

```
backend/app/harness/
├── models.py configuration.py    # data structures and environment settings
├── scenario_registry.py dataset_loader.py
├── assertions.py evaluator.py    # structural checks and AgentResult contract
├── metrics.py                    # rates with correct denominators
├── context.py run_store.py       # isolated context and API run registry
├── report_generator.py           # JSON/Markdown, sanitisation, load/list
├── runner.py                     # selection, execution, CLI, background entry
├── datasets/routing.json
└── scenarios/                    # seven scenario categories
```

`app/routers/harness.py` exposes the HTTP surface; `frontend/src/pages/HarnessPage.tsx`
and `services/harness.service.ts` provide the dashboard.

## 12.3 Execution Flow

```mermaid
flowchart TD
    A[CLI or POST /api/v1/harness/run] --> B[Select suite, category or scenario]
    B --> C[Build isolated context: temp SQLite, provider, real agent]
    C --> D[Execute scenarios sequentially]
    D --> E[Exception or timeout becomes a failure]
    E --> F[Calculate metrics]
    F --> G[Write JSON and Markdown reports]
```

The CLI waits for completion. The API creates a run record, returns `202 Accepted`, and
executes `run_from_api()` in `asyncio.create_task`, so traffic is not blocked.

Each run creates a temporary SQLite database with `tempfile.mkdtemp()`, synthetic users,
and a FastAPI `get_db` override pointing at the harness session factory. Uploaded test
files are deleted, reports are redacted, and `MockProvider` is the default. An invalid
configured provider falls back with a recorded reason in `environment.note`.

## 12.4 Evaluator and Assertions

`evaluate_agent_result()` checks the `AgentResult` contract without interpreting content.
It verifies the presence and type of `success`, `request_id`, `intent`,
`selected_skill`, `provider`, `response`, `tools_used`, `execution_time_ms`, `status`
and `warnings`. It rejects an empty completed response, a response longer than 20,000
characters, an unknown status, and `success=True` with a non-completed status.

`Checks` collects named assertions with `equals`, `contains`, `missing`, `at_least`,
`no_secrets` and `raises`. `no_secrets` scans for API-key, bearer-token, password and
key-assignment patterns. `ctx.result(checks, actual=...)` fills the scenario metadata and
derives the status from the assertions or an explicit skip reason. An exception or
timeout is a failure, never a pass.

## 12.5 Categories and Coverage

| Category | Scenarios | What is verified |
|---|---|---|
| Routing | 10 | Nine intents map correctly; labelled dataset accuracy |
| Skills | 8 | Six skills execute, validate, persist and fail honestly |
| Tools | 11 | Nine tools, invalid input, empty data, unavailable web search |
| Memory | 7 | Save, retrieve, update, delete, clear, ranking, toggle, isolation |
| Security | 12 | 401/403, tokens, isolation, injection, traversal, unsafe input |
| Output | 6 | Required fields, malformed results, empty input, length bound |
| Regression | 6 | Health, auth, upload, agent chat, memory API, skill catalogue |

Total: **60 scenarios**. Web search is the single expected skip when no provider is set.

## 12.6 Metrics and Denominators

- `executed = passed + failed`, so skipped scenarios never inflate the denominator.
- `pass_rate = passed / (passed + failed) × 100`; category rates use the same formula.
- A zero denominator produces `null`, printed as `unavailable`.
- Average duration excludes skipped scenarios.

Named metrics are `intent_routing_accuracy`, `skill_execution_success_rate`,
`tool_execution_success_rate`, `memory_retrieval_success_rate`,
`response_validation_success_rate` and `security_test_pass_rate`.

## 12.7 Reports and Preservation

Each run writes `backend/reports/harness/<run_id>.json` and `<run_id>.md`. The Markdown
report contains metadata, provider mode, metrics, category and scenario tables, failures
with assertion details, skips and the structural-evaluation disclaimer; the JSON report
is the machine-readable equivalent.

Payloads are sanitised: password, token, secret, API key and authorization keys are
redacted, and secret-shaped values are replaced. Unique filenames preserve earlier runs.
The API lists history by reading the JSON files, so reports survive restarts; only the
"running" state of an API-started run is held in memory.

## 12.8 Authorization

Execution is gated by `require_harness_admin`:

1. `HARNESS_ENABLED=false` returns `403 HARNESS_DISABLED`.
2. An email in `HARNESS_ADMIN_EMAILS` is allowed.
3. If the allow-list is empty, only the earliest registered account is the bootstrap administrator.
4. Every other account receives `403 HARNESS_FORBIDDEN`.

Registration never grants administrator rights. Reading runs and reports requires
authentication but not administrator rights, because reports contain no student data.

## 12.9 CLI and API Usage

```powershell
cd backend
python -m app.harness.runner --suite all
python -m app.harness.runner --category routing
python -m app.harness.runner --scenario calculator_safe_expression
```

Valid categories are `routing`, `skills`, `tools`, `memory`, `security`, `output` and
`regression`; the only suite is `all`. The process exits with zero when no scenario fails.

The API provides `POST /api/v1/harness/run` with exactly one selector, plus
`GET /api/v1/harness/runs`, `/runs/{id}` and `/runs/{id}/report`. Anonymous access
returns `401`; a non-administrator `POST /run` returns `403`; an administrator receives
`202` and the run reaches `completed`; report download returns `200` with secret-free Markdown.

## 12.10 Final Results

The final full run was `harness-20261205T163802Z-468` with `MockProvider`:

```
Total: 60  Passed: 59  Failed: 0  Skipped: 1
Pass rate (passed / executed): 100.00%
Average duration: 306.1 ms
intent_routing_accuracy:           100.00%
skill_execution_success_rate:      100.00%
tool_execution_success_rate:       100.00%
memory_retrieval_success_rate:     100.00%
response_validation_success_rate:  100.00%
security_test_pass_rate:           100.00%
```

Category totals are routing 10, skills 8, tools 11, memory 7, security 12, output 6 and
regression 6. The single skip is `web_search_reports_unavailable` because no provider
and key were configured. It is excluded from the denominator and is not a pass. Both
reports are preserved in `backend/reports/harness/`.

## 12.11 What the Harness Does Not Measure

- It does not grade factual accuracy; it checks structure, routing, persistence and security boundaries.
- It does not evaluate an LLM planner; routing accuracy measures the keyword classifier.
- It does not exercise a real LLM by default; the final run used `MockProvider`.
- It does not evaluate live web search unless a provider and key are configured.
- It does not test OCR, embedding search or multi-turn conversation, which are absent.
- It is not a performance benchmark or an exhaustive penetration test.
