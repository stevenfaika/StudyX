# Harness Test Results (Step 10)

Execution date: **2026-12-05** (Asia/Shanghai)

## 1. Backend unit / integration tests

Command:

```bash
cd backend
python -m pytest -q
```

Result:

```
205 passed
```

Breakdown (existing suites unchanged, Step 10 additions in bold):

| Suite | Tests |
|---|---|
| `test_health.py` | 4 |
| `test_auth.py` | 11 |
| `test_documents.py` | 10 |
| `test_crud.py` | 12 |
| `test_agent.py` | 35 |
| `test_skills.py` | 47 |
| `test_tools.py` | 59 |
| `test_memory.py` | 12 |
| **`test_harness.py`** | **17** |
| **Total** | **205 passed** |

No existing test was weakened or deleted.

## 2. Harness evaluation suite

Command:

```bash
cd backend
python -m app.harness.runner --suite all
```

Result:

```
Run id:   harness-20261205T083004Z-206
Provider: mock
Total: 60  Passed: 59  Failed: 0  Skipped: 1
Pass rate (passed / executed): 100.00%
Average duration: 644.0 ms

intent_routing_accuracy:             100.00%
skill_execution_success_rate:        100.00%
tool_execution_success_rate:         100.00%
memory_retrieval_success_rate:       100.00%
response_validation_success_rate:    100.00%
security_test_pass_rate:             100.00%
```

The single skip is intentional and honest:

```
[SKIP] web_search_reports_unavailable —
Web search is not configured. Set WEB_SEARCH_PROVIDER and WEB_SEARCH_API_KEY to enable it.
```

Category verification:

| Category | Scenarios | Passed | Failed | Skipped |
|---|---|---|---|---|
| Routing | 10 | 10 | 0 | 0 |
| Skills | 8 | 8 | 0 | 0 |
| Tools | 11 | 10 | 0 | 1 |
| Memory | 7 | 7 | 0 | 0 |
| Security | 12 | 12 | 0 | 0 |
| Output | 6 | 6 | 0 | 0 |
| Regression | 6 | 6 | 0 | 0 |
| **Total** | **60** | **59** | **0** | **1** |

## 3. Generated reports

```
backend/reports/harness/harness-20261205T083004Z-206.json
backend/reports/harness/harness-20261205T083004Z-206.md
```

Both files contain the run id, timestamps, environment, provider mode, metrics,
per-scenario results, failure details (none), the skip explanation and the
structural-evaluation disclaimer. Previous runs are preserved; filenames are
unique per run.

## 4. API verification

Verified through the harness security scenarios and `test_harness.py`:

| Check | Result |
|---|---|
| `POST /api/v1/harness/run` without token | 401 |
| `POST /api/v1/harness/run` as non-allow-listed user | 403 `HARNESS_FORBIDDEN` |
| `POST` with two selectors / unknown category / unknown scenario | 422 |
| Authorized run | 202 `queued`, then `completed` |
| `GET /api/v1/harness/runs/{id}` | real stored summary |
| `GET /api/v1/harness/runs/{id}/report` | Markdown report |
| Unknown run id | 404 |
| Malformed run id | 400 |

## 5. Frontend

```bash
cd frontend
npm test
```

```
Test Files  10 passed (10)
     Tests  39 passed (39)
```

The four new tests cover metric rendering, the empty state, starting a run and
surfacing an authorization error.

```bash
npm run build
```

```
tsc --noEmit && vite build
✓ 2105 modules transformed
dist/assets/index-B7qoYdXn.css   37.92 kB
dist/assets/index-CB7Un5LH.js   845.54 kB
✓ built
```

TypeScript strict compilation succeeds. Vite still prints its advisory about
the main chunk size (pre-existing; no code splitting added in Step 10).

## 6. Honest limitations observed

- `web_search` is skipped because no provider/key is configured in this
  environment. It was **not** reported as passing.
- The metrics prove structural and security behaviour. They do not prove that
  generated explanations are factually correct.
- Only `MockProvider` was exercised. A real provider can be used by setting
  `LLM_PROVIDER=openai_compatible` and a key, but that was not run here (no key,
  and it would make results non-deterministic).
- No failures remained at the end of this run.
