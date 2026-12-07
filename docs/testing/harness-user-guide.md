# Harness User Guide (Step 10)

## 1. What it does

The StudyX harness runs real evaluation scenarios against the AI agent and
writes a JSON + Markdown report. It is meant for developers and administrators,
not for normal students.

- **Deterministic by default** — `MockProvider` needs no API key.
- **Isolated** — a temporary SQLite database is created and deleted per run.
- **Honest** — skipped scenarios are reported as skipped, never as passed.

## 2. Prerequisites

```bash
cd backend
pip install -r requirements.txt
```

No extra package is required for the harness beyond the application
dependencies. The default `.env` works (`LLM_PROVIDER=mock`).

## 3. Running from the CLI

```bash
cd backend

# Every scenario
python -m app.harness.runner --suite all

# One category
python -m app.harness.runner --category routing
python -m app.harness.runner --category skills
python -m app.harness.runner --category tools
python -m app.harness.runner --category memory
python -m app.harness.runner --category security
python -m app.harness.runner --category output
python -m app.harness.runner --category regression

# One scenario
python -m app.harness.runner --scenario correct_homework_skill_routing
```

Optional: add `--quiet` to print only the final summary.

Exit code is `0` when no scenario failed and `1` when at least one failed; `2`
means invalid arguments.

Terminal output shows a real line per scenario:

```
[PASS] calculator_safe_expression (0 ms)
[SKIP] web_search_reports_unavailable — Web search is not configured...
[FAIL] some_scenario (12 ms) — expected ... actual ...
```

## 4. Reading reports

Reports are written to `backend/reports/harness/`:

```
harness-YYYYMMDDTHHMMSSZ-mmm.json
harness-YYYYMMDDTHHMMSSZ-mmm.md
```

Each run id is unique, so previous reports are preserved. The Markdown report is
the easiest to read; the JSON file is the machine-readable source used by the
dashboard. Secrets and tokens are redacted before writing.

## 5. HTTP API

| Method | Path | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/harness/run` | administrator | Start a run (returns `202` and a run id) |
| `GET` | `/api/v1/harness/runs` | authenticated | List recent runs |
| `GET` | `/api/v1/harness/runs/{run_id}` | authenticated | Full run result |
| `GET` | `/api/v1/harness/runs/{run_id}/report` | authenticated | Markdown report |

Request body for `POST` must contain exactly one selector:

```json
{ "suite": "all" }
{ "category": "security" }
{ "scenario": "calculator_safe_expression" }
```

Execution runs in a background task; the HTTP request returns immediately.

Example:

```bash
TOKEN="<your JWT>"
curl -X POST http://localhost:8000/api/v1/harness/run \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"category":"security"}'
```

## 6. Administrator configuration

Execution is restricted by `require_harness_admin`:

```bash
# backend/.env
HARNESS_ENABLED=true
HARNESS_ADMIN_EMAILS=owner@example.com,dev@example.com
```

- Emails are matched case-insensitively.
- If `HARNESS_ADMIN_EMAILS` is **empty**, only the **earliest registered
  account** is treated as the bootstrap administrator.
- Registration never grants administrator rights to everyone.
- `HARNESS_ENABLED=false` disables execution entirely (403
  `HARNESS_DISABLED`).

After changing `.env`, restart the backend. Reports are readable by any
authenticated user because they contain no student data.

## 7. Dashboard

Sign in, then open **Harness** in the sidebar (`/harness`).

- Summary cards: total, pass rate, failed, skipped.
- Evaluation metric table and per-category pass rates.
- Scenario list: status, duration, expected vs actual, assertions, error and
  skip reason.
- Recent reports: click a run to load its stored results.
- Buttons: **Run all scenarios** and one button per category.
- States: loading skeleton, empty state, error alert (including the 403 message
  when the signed-in account is not an administrator).

The dashboard calls only the real endpoints above; it never invents metrics.

## 8. Using a real LLM (optional)

```bash
# backend/.env
LLM_PROVIDER=openai_compatible
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
LLM_API_BASE=https://api.openai.com/v1
```

The report will record the real provider mode. If configuration is invalid the
harness falls back to `MockProvider` and records the reason in
`environment.note`. Never commit a real key.

## 9. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `403 HARNESS_FORBIDDEN` | Your email is not in `HARNESS_ADMIN_EMAILS`, and you are not the earliest account. Add your email and restart. |
| `403 HARNESS_DISABLED` | `HARNESS_ENABLED=false`. Set it to `true`. |
| `422 HARNESS_SELECTION_INVALID` | Send exactly one of `suite`, `category`, `scenario`; use a real category/scenario id. |
| `404 HARNESS_RUN_NOT_FOUND` | The run id does not exist and no report file is present. Check `reports/harness/`. |
| `web_search_reports_unavailable` is skipped | Expected without `WEB_SEARCH_PROVIDER` and `WEB_SEARCH_API_KEY`. |
| A scenario fails after a code change | Read the report’s failure section; the assertion names the broken contract. Fix the code, not the test. |

## 10. Limitations

- The harness measures contracts, routing, persistence and security — not the
  factual quality of AI prose.
- Routing uses the deterministic classifier; it does not evaluate an LLM
  planner.
- Web search is skipped unless configured.
- API run state is in memory; completed reports survive restarts, “running”
  state does not.
- No OCR, embedding search or multi-turn conversation tests exist because those
  features are not implemented yet.
