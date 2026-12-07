# Harness Evaluation Metrics (Step 10)

## 1. Principles

- A skipped scenario is **never** counted as passed.
- A metric is either computed from real results or reported as `unavailable`;
  it is never guessed.
- Rates that describe a category use only scenarios in that category.
- The pass rate denominator is **executed** scenarios (`passed + failed`), not
  the total number of scenarios.

## 2. Run-level metrics

| Metric | Definition | Denominator |
|---|---|---|
| `total_scenarios` | Number of selected scenarios | — |
| `passed` | `status == passed` | — |
| `failed` | `status == failed` | — |
| `skipped` | `status == skipped` | — |
| `executed` | `passed + failed` | — |
| `pass_rate` | `passed / executed × 100` | executed |
| `average_duration_ms` | Mean `duration_ms` of executed scenarios | executed |

If `executed == 0`, `pass_rate` and `average_duration_ms` are `null`
(“unavailable”). JSON uses `null`; the dashboard prints `unavailable`; the
Markdown report prints `unavailable`.

## 3. Category metrics

For every category (`routing`, `skills`, `tools`, `memory`, `security`,
`output`, `regression`) the report contains:

```json
"categories": {
  "security": { "total": 12, "passed": 12, "failed": 0, "skipped": 0, "pass_rate": 100.0 }
}
```

`pass_rate` uses `passed / (passed + failed)` for that category.

## 4. Evaluation rates

| Metric | Category | Meaning |
|---|---|---|
| `intent_routing_accuracy` | routing | Share of routing scenarios that classified the request correctly |
| `skill_execution_success_rate` | skills | Share of skill scenarios that executed and returned the expected contract |
| `tool_execution_success_rate` | tools | Share of tool scenarios that behaved correctly (including correct rejection) |
| `memory_retrieval_success_rate` | memory | Share of memory scenarios that saved/retrieved/isolated data correctly |
| `response_validation_success_rate` | output | Share of response-contract scenarios that passed |
| `security_test_pass_rate` | security | Share of security scenarios that passed |

Each rate is `passed / executed` within its category, or `null` when nothing in
that category was executed. A skipped scenario reduces neither the numerator
nor the denominator.

## 5. Worked example

Suppose a run selects 4 routing scenarios:

- 2 passed, 1 failed, 1 skipped.

Then:

- executed = 3
- pass_rate = 2 / 3 × 100 = **66.67 %**
- `intent_routing_accuracy` = 66.67 %
- `skipped` = 1 (reported separately, not counted as success)

## 6. What the metrics do and do not measure

Measured deterministically:

- the classifier’s intent for labelled messages;
- that each skill executes, validates input and persists the expected rows;
- that each tool handles normal and invalid input and enforces ownership;
- memory lifecycle and cross-user isolation;
- authentication, authorization and input-sanitisation boundaries;
- response structure, required fields and length limits.

**Not measured:**

- factual correctness of generated explanations;
- pedagogical quality or helpfulness;
- fluency or readability;
- real LLM behaviour beyond “the call completed and was validated”;
- human-judged safety of the content itself.

These require human review or an LLM-as-judge design and are explicitly out of
scope for Step 10. The Markdown report repeats this limitation so results are
never presented as a quality score for AI answers.

## 7. Where metrics appear

- CLI: final block printed to the terminal.
- `reports/harness/<run_id>.json` → `metrics`.
- `reports/harness/<run_id>.md` → summary and category tables.
- `GET /api/v1/harness/runs/{run_id}` → `metrics`.
- Frontend `HarnessPage` → cards, metric table and category table.
