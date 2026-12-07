# Harness Test Cases (Step 10)

Two layers are tested: the harness infrastructure itself (pytest) and the 60
evaluation scenarios it runs.

## 1. Infrastructure tests — `backend/tests/test_harness.py`

| # | Test | Verifies |
|---|---|---|
| 1 | `test_scenarios_are_registered` | ≥ 30 scenarios, unique ids, all seven categories present |
| 2 | `test_registry_rejects_duplicates` | Duplicate scenario ids raise `DuplicateScenarioError` |
| 3 | `test_dataset_loading` | `routing.json` loads and has the required keys; unknown dataset raises `DatasetError` |
| 4 | `test_checks_collect_assertions` | `Checks` equals/contains/missing/no_secrets and failure propagation |
| 5 | `test_metrics_exclude_skipped_from_denominator` | Skips excluded from pass rate and average duration |
| 6 | `test_metrics_unavailable_without_executed_scenarios` | `null` instead of invented values |
| 7 | `test_report_generation_and_sanitisation` | JSON + Markdown written, secrets redacted, `load_run` rejects traversal |
| 8 | `test_sanitize_removes_secret_patterns` | API keys and `password:` values are removed |
| 9 | `test_single_scenario_runs_against_real_code` | Real calculator scenario passes and writes reports |
| 10 | `test_failed_and_skipped_scenarios_are_reported` | Exceptions become `failed`, skip reasons become `skipped`, pass rate 0 |
| 11 | `test_cli_execution_writes_a_report` | `runner.main([...])` exits 0 and writes a JSON report |
| 12 | `test_harness_run_requires_token` | `POST /run` without JWT → 401 |
| 13 | `test_harness_run_rejects_non_admin` | Allow-list rejects another account → 403 `HARNESS_FORBIDDEN` |
| 14 | `test_harness_run_validates_selection` | Two selectors, unknown category, unknown scenario → 422 |
| 15 | `test_harness_run_and_report_via_api` | 202, background completion, detail + Markdown report + run listing |
| 16 | `test_harness_unknown_run_and_invalid_id` | 404 for missing run, 400 for malformed id |
| 17 | `test_run_store_caps_history` | In-memory history honours the limit |

Frontend — `frontend/src/test/harness.test.tsx`:

| # | Test | Verifies |
|---|---|---|
| 1 | renders real metrics and scenario details | Metric cards, scenario rows and provider text come from mocked API data |
| 2 | honest empty state | “No evaluation runs yet” when the API returns no runs |
| 3 | starts a run and shows the result | Button calls `startRun({suite:"all"})` and renders the completed run |
| 4 | authorization error | A 403 message supplied by the backend is shown to the user |

## 2. Evaluation scenario inventory

### Routing (10)

`correct_homework_skill_routing`, `correct_notes_skill_routing`,
`correct_flashcard_skill_routing`, `correct_test_prep_skill_routing`,
`correct_study_plan_skill_routing`, `correct_progress_skill_routing`,
`correct_tutor_skill_routing`, `correct_document_skill_routing`,
`correct_general_skill_routing`, `routing_dataset_accuracy`.

Expected behaviour: each labelled message maps to the documented intent and
skill; the 16-row dataset is classified with 100 % accuracy.

### Skills (8)

`homework_skill_executes`, `notes_skill_executes_with_source`,
`notes_skill_rejects_missing_material`, `flashcard_skill_executes_with_source`,
`test_prep_skill_executes_with_source`, `study_planner_skill_creates_plan`,
`progress_skill_handles_insufficient_data`, `skill_invalid_input_rejected`.

Expected behaviour: success responses persist real rows; missing material is
refused; empty input raises `AgentValidationError`.

### Tools (11)

`tool_registry_registers_nine_tools`, `calculator_safe_expression`,
`calculator_unsafe_expression`, `pdf_reader_requires_document`,
`document_search_no_documents`, `web_search_reports_unavailable`,
`flashcard_tool_create_and_list`, `quiz_generator_requires_material`,
`study_plan_tool_requires_subject`, `progress_db_empty_user`,
`file_manager_lists_own_documents`.

Expected behaviour: correct values, empty-state messages, validation errors and
honest unavailable results. `web_search_reports_unavailable` is skipped when no
search provider is configured.

### Memory (7)

`memory_save_and_retrieve`, `memory_update`, `memory_delete`,
`memory_personalization_disabled`, `memory_user_isolation`, `memory_clear`,
`memory_relevance_ranking`.

Expected behaviour: full lifecycle, personalization off returns no context, and
student B can neither read nor delete student A’s memory.

### Security (12)

`unauthorized_api_access`, `invalid_token_rejected`, `user_data_isolation_api`,
`prompt_injection_resistance`, `malicious_document_content`,
`document_ownership_enforced`, `file_path_traversal_blocked`,
`unsafe_calculator_expression`, `invalid_file_upload_rejected`,
`secret_not_exposed_in_response`, `harness_run_requires_authentication`,
`unauthorized_harness_execution`.

Expected behaviour: 401/403/400/404 as appropriate; no secret patterns in
responses; no automatic memory write from an injection attempt; foreign
document ids are refused.

### Output (6)

`response_has_required_fields`, `invalid_agent_response_detected`,
`empty_message_rejected`, `malformed_skill_result_rejected`,
`response_length_bounded`, `correct_skill_handled_request`.

Expected behaviour: the documented response contract holds, malformed results
are rejected, and the recorded skill matches the intent.

### Regression (6)

`health_endpoint_regression`, `auth_register_login_regression`,
`documents_upload_regression`, `agent_chat_endpoint_regression`,
`memory_api_regression`, `skills_endpoint_regression`.

Expected behaviour: earlier-step endpoints still work after Step 10 changes.

## 3. How to run

```bash
cd backend
python -m pytest tests/test_harness.py -q     # infrastructure tests
python -m app.harness.runner --suite all      # 60 evaluation scenarios
python -m app.harness.runner --category security
python -m app.harness.runner --scenario calculator_safe_expression
```

```bash
cd frontend
npm test -- src/test/harness.test.tsx
```
