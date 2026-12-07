# Harness Engineering Design (Step 10)

## 1. Goal

StudyX must be able to prove, automatically and honestly, that its AI agent
behaves correctly. The harness executes the **real** application components —
the `AgentOrchestrator`, the six study skills, the nine tools, memory services,
authentication and the FastAPI routes — and records what actually happened.

Two rules govern the design:

1. **Never fabricate a result.** A scenario passes only when real code returns
   the expected value. If a dependency is unavailable (for example web search
   without a provider), the scenario is `skipped` and the reason is recorded.
2. **Never touch student data.** Every run creates a brand-new temporary SQLite
   database. The application database is never opened by the harness.

## 2. Package layout

```
backend/app/harness/
├── __init__.py              # public exports
├── models.py                # Category, Status, Assertion, ScenarioResult, RunSummary
├── configuration.py         # HarnessConfig + environment loading
├── scenario_registry.py     # @scenario decorator + ScenarioRegistry
├── dataset_loader.py        # JSON datasets (routing.json)
├── assertions.py            # Checks (reusable assertions)
├── evaluator.py             # evaluate_agent_result (response contract)
├── metrics.py               # calculate_metrics (correct denominators)
├── report_generator.py      # JSON + Markdown, sanitisation, load/list
├── context.py               # HarnessContext: isolated DB, users, API client
├── run_store.py             # in-memory registry for API-started runs
├── runner.py                # CLI + background execution
├── datasets/
│   └── routing.json         # 16 labelled routing messages
└── scenarios/
    ├── __init__.py
    ├── routing.py           # 10 scenarios
    ├── skills.py            # 8 scenarios
    ├── tools.py             # 11 scenarios
    ├── memory.py            # 7 scenarios
    ├── security.py          # 12 scenarios
    ├── output.py            # 6 scenarios
    └── regression.py        # 6 scenarios
```

`app/routers/harness.py` exposes the HTTP surface; the React page lives at
`frontend/src/pages/HarnessPage.tsx` with `services/harness.service.ts`.

## 3. Execution flow

```
CLI / POST /api/v1/harness/run
        │
        ▼
select_scenarios(suite | category | scenario)
        │
        ▼
build_context()
  ├─ build_provider()            → configured provider or MockProvider fallback
  ├─ temp dir + SQLite file      → Base.metadata.create_all()
  ├─ build_default_tool_registry()
  └─ AgentOrchestrator(real skills + tools + prompt manager)
        │
        ▼
for each scenario (sequential, per-scenario timeout):
  ctx.scenario = registered metadata
  result = await scenario(ctx)
  exceptions / timeouts  → failed result (never a pass)
        │
        ▼
calculate_metrics(results)
        │
        ▼
write_reports()  → backend/reports/harness/<run_id>.json / .md
```

The API path calls the same `run_harness()` inside `asyncio.create_task`, so the
HTTP request returns `202 Accepted` immediately and normal traffic is not
blocked.

## 4. Isolation model

| Concern | Control |
|---|---|
| Database | `tempfile.mkdtemp()` + `sqlite+aiosqlite:///<temp>/harness.db`; disposed and deleted after the run |
| Student data | No connection to the application DB; users are synthetic |
| Uploads | API upload scenarios create a unique test user; the uploaded document is deleted in the same scenario |
| API sessions | `app.dependency_overrides[get_db]` points FastAPI at the harness session factory, then is removed |
| Reports | Only run metadata, assertions and response text; secrets are redacted before writing |
| LLM | `MockProvider` by default; a configured provider can be used but the report always records `provider_mode` |

## 5. Provider modes

`runner.build_context()` calls `build_provider(settings)`:

- `LLM_PROVIDER=mock` (default) → `MockProvider`, deterministic, no network.
- `LLM_PROVIDER=openai_compatible` with a key → the real provider.
- A configured-but-invalid provider raises `LLMConfigurationError`; the harness
  then falls back to `MockProvider` **and records the fallback reason** in
  `environment.note`. The report never labels mock output as real AI output.

## 6. Scenario contract

A scenario is an async function registered with metadata:

```python
@scenario(
    id="calculator_safe_expression",
    name="Calculator evaluates safe arithmetic",
    category=Category.TOOLS,
    description="...",
    expected="2 + 3 * 4 = 14",
)
async def calculator_safe_expression(ctx: HarnessContext):
    result = await ctx.tool_registry.execute("calculator", {"expression": "2 + 3 * 4"})
    checks = Checks()
    checks.equals("result_value", result.get("result"), 14)
    return ctx.result(checks, actual=f"result={result.get('result')}")
```

`ctx.result()` fills the scenario id, name, category, description and expected
text from the registry, and derives `passed` / `failed` / `skipped` from the
assertions or an explicit `skip_reason`.

## 7. Categories and coverage

| Category | Scenarios | What is verified |
|---|---|---|
| Routing | 10 | 9 intents map to the correct skill; 16-row dataset accuracy |
| Skills | 8 | All six skills execute, validate input, persist, and fail honestly |
| Tools | 11 | All nine tools, normal + invalid input, empty data, unavailable web search |
| Memory | 7 | Save, retrieve, update, delete, clear, ranking, personalization off, cross-user isolation |
| Security | 12 | 401/403, token validation, API isolation, prompt injection, malicious documents, traversal, unsafe calculator, upload rejection, secret exposure |
| Output | 6 | Required fields, malformed result detection, empty input, validator, length bound, correct skill |
| Regression | 6 | Health, auth register/login, document upload, agent chat, memory API, skill catalogue |

Total: **60 scenarios**. Web search is the single expected skip when no search
provider is configured.

## 8. Authority and access control

Execution is restricted by `require_harness_admin`:

1. `HARNESS_ENABLED=false` → 403 `HARNESS_DISABLED`.
2. Email appears in `HARNESS_ADMIN_EMAILS` → allowed.
3. Allow-list empty → **only the earliest registered account** is the bootstrap
   administrator.
4. Otherwise → 403 `HARNESS_FORBIDDEN`.

Registration never grants administrator rights. Reading reports requires
authentication but not administrator rights, because reports contain no student
data.

## 9. Frontend dashboard

`HarnessPage` reads only the real API:

- latest completed run + totals, pass rate, failures, skips;
- evaluation metric table and per-category table;
- per-scenario details with assertions, failure text and skip reasons;
- recent runs loaded from `GET /runs`, preserved across restarts by reading the
  JSON reports on disk;
- run buttons for all seven categories plus “Run all scenarios”, with loading,
  empty and error states. A 403 is surfaced as a clear permission message.

## 10. Known limitations

- Structural checks are **not** a human evaluation of factual accuracy.
- Routing accuracy measures the deterministic classifier, not an LLM planner.
- `web_search` is skipped unless `WEB_SEARCH_PROVIDER` and its key are set.
- The in-memory run registry is per process; durable history comes from report
  files.
- API-started runs are visible to the process that started them; a restart
  loses “running” state but not completed reports.
- The harness does not test OCR, embeddings or multi-turn conversations because
  those features do not exist yet.
