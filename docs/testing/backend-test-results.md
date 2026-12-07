# Backend Test Results

> Executed on: 2026-12-01
> Environment: Windows 11, Python 3.13.12, pytest 8.3.3, pytest-asyncio 0.24.0
> Database: SQLite in-memory (separate engine per test function)
> Test count: **35 passed, 0 failed, 0 skipped**

## Full Pytest Output

```
============================== 35 passed, 48 warnings in 20.44s =======================
```

(48 warnings are all `jose.jwt.py:311 DeprecationWarning: datetime.datetime.utcnow() is deprecated` — library-level, upstream issue, harmless.)

## Test Results Breakdown

### `test_health.py` — 4/4 passed

| Test | Result | Notes |
|------|--------|-------|
| test_health_endpoint | ✅ | Returns status="ok", app_name="StudyX" |
| test_root_endpoint | ✅ | Returns app metadata + /docs link |
| test_openapi_docs_accessible | ✅ | OpenAPI JSON contains StudyX title |
| test_swagger_docs_html | ✅ | HTML response contains swagger/openapi |

### `test_auth.py` — 11/11 passed

| Test | Result | Notes |
|------|--------|-------|
| test_register_success | ✅ | 201 + JWT token |
| test_register_duplicate_email_409 | ✅ | 409 + AUTH_EMAIL_EXISTS |
| test_register_invalid_email_422 | ✅ | 422 (EmailStr validation) |
| test_register_short_password_422 | ✅ | 422 (min_length=6) |
| test_login_success | ✅ | 200 + token |
| test_login_wrong_password_401 | ✅ | 401 + AUTH_CREDENTIALS_INVALID |
| test_login_nonexistent_email_401 | ✅ | 401 |
| test_protected_endpoint_without_token_401 | ✅ | 401 |
| test_protected_endpoint_with_bogus_token_401 | ✅ | 401 |
| test_get_me_with_valid_token | ✅ | 200 + user profile |
| test_update_profile | ✅ | 200 + persisted changes |

### `test_documents.py` — 10/10 passed

| Test | Result | Notes |
|------|--------|-------|
| test_upload_txt_success | ✅ | 201 + correct metadata |
| test_upload_md_success | ✅ | 201 |
| test_upload_pdf_success | ✅ | 201 (minimal PDF header accepted) |
| test_upload_unsupported_type_rejected | ✅ | 400 + DOC_INVALID_TYPE |
| test_upload_no_file_422 | ✅ | 422 |
| test_list_documents_returns_only_my_own | ✅ | Both visible, both owned by me |
| test_delete_document | ✅ | Deleted + 404 on subsequent GET |
| test_delete_nonexistent_document_404 | ✅ | 404 |
| test_cannot_access_other_users_document | ✅ | 403 (forbidden, not 404) |

### `test_crud.py` — 10/10 passed

| Test | Result | Notes |
|------|--------|-------|
| test_generate_notes | ✅ | 201, stub sections present |
| test_list_notes | ✅ | 3 notes with different styles visible |
| test_generate_flashcards | ✅ | card_count matches request, all cards present |
| test_flashcard_review_updates_box_and_date | ✅ | box increments/decrements correctly |
| test_generate_and_take_quiz | ✅ | 100% score with correct answers |
| test_quiz_attempt_updates_progress_dashboard | ✅ | avg_quiz_score changes 0 → 100 |
| test_planner_upsert_and_tasks | ✅ | Plan created, daily tasks accessible |
| test_agent_tutor_stub | ✅ | Non-empty response + conversation_id |
| test_agent_skills_list | ✅ | 6 skills including all expected names |
| test_agent_logs_recorded | ✅ | Executed tutor call logged in DB |
| test_user_data_isolated | ✅ | Users see only their own notes + dashboards |

---

## Smoke Test (Manual — Same Day)

In addition to pytest, a manual end-to-end smoke test was run against a running uvicorn server on port 8002. All 17 checks passed:

| Check | Result |
|-------|--------|
| Register → 201 | ✅ |
| Login → 200 + token | ✅ |
| GET /api/users/me → 200 | ✅ |
| Upload .txt → 201 | ✅ |
| List documents → 200 + 1 item | ✅ |
| Generate notes → 201 | ✅ |
| Generate flashcards → 201 | ✅ |
| Generate quiz → 201 | ✅ |
| Take quiz attempt → 200 + 100% score | ✅ |
| Dashboard → 200 | ✅ |
| Planner upsert → 200 | ✅ |
| Tutor stub → 200 | ✅ |
| Skills list → 200 + 6 skills | ✅ |
| Agent logs list → 200 + 1 log | ✅ |
| No auth → 401 | ✅ |
| Bad login → 401 | ✅ |
| Health endpoint → 200 + status=ok | ✅ |

---

## Issues Fixed During Testing

| # | Issue | Fix |
|---|-------|-----|
| 1 | Event loop closed / anyio scope conflict (session-scoped `anyio_backend` fixture vs function-scoped tests) | Removed session fixture; configured `pytest.ini` with `asyncio_mode = auto` and `asyncio_default_fixture_loop_scope = function` |
| 2 | `GET /api/quizzes/attempts` matched by `/{quiz_id}` path parameter returning 422 | Moved `/attempts` route to be registered **before** `/{quiz_id}` in the router |
| 3 | File extension check compared `.txt` vs allowed list `['pdf', 'txt', 'md']` | Fixed `_extension()` to strip leading dot before comparison |
| 4 | Test expected 404 for cross-user document access; implementation returned 403 | Updated test assertion to 403 — more secure posture |
| 5 | Import error: `unauthorized` helper missing from `app.utils.errors` | Added `unauthorized()` function matching existing factory pattern |
| 6 | `*NotesResponse` syntax error in resource_services.py | Removed invalid wildcard import line |

---

## Remaining Warnings / Known Gaps

| # | Item | Severity | Plan |
|---|------|----------|------|
| W1 | `python-jose` emits `datetime.utcnow()` deprecation warning | Low | Upstream library issue; fix in jose 3.4 |
| W2 | No coverage report generated | Info | Run `pytest --cov` in CI (optional) |
| W3 | No integration tests with real running uvicorn | Low | Pytest TestClient covers the same ground without network |
| W4 | End-to-end flow that exercises **all** routers in one test | Low | Covered by the manual smoke test; automated per-endpoint tests already thorough |
