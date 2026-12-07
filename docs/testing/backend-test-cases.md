# Backend Test Cases

## Methodology

Tests use **pytest 8.3 + pytest-asyncio 0.24 + httpx AsyncClient**. Each test function gets its own:
- Fresh async SQLite in-memory engine
- Fresh DB session with tables created + dropped
- Fresh `AsyncClient` with `get_db` dependency overridden

This gives complete isolation between tests — no data leaks, no coupling, no order dependencies.

### Key fixtures (`tests/conftest.py`)

| Fixture | Scope | Purpose |
|---------|-------|---------|
| `db_session` | function | Creates engine, tables, yields session, drops tables, disposes engine |
| `client` | function | Overrides `get_db` dep, provides httpx `AsyncClient` on `http://test` |
| `auth_headers` | function | Registers + logs in a unique user per test, returns `{"Authorization": "Bearer ..."}` |

---

## Test Files and Cases

### `tests/test_health.py` — 4 tests

| Test | What it verifies |
|------|------------------|
| `test_health_endpoint` | `GET /api/health` returns 200 with status=ok, app_name="StudyX", sqlite DB URL |
| `test_root_endpoint` | `GET /` returns 200 with app name, version, docs URL |
| `test_openapi_docs_accessible` | `GET /openapi.json` returns valid OpenAPI spec with "StudyX" title |
| `test_swagger_docs_html` | `GET /docs` returns HTML containing swagger/openapi |

### `tests/test_auth.py` — 11 tests

| Test | What it verifies |
|------|------------------|
| `test_register_success` | Fresh email → 201, token with `access_token` + `token_type=bearer` |
| `test_register_duplicate_email_409` | Same email twice → second returns 409 with error_code AUTH_EMAIL_EXISTS |
| `test_register_invalid_email_422` | `"not-an-email"` → 422 (EmailStr validation) |
| `test_register_short_password_422` | Password < 6 chars → 422 |
| `test_login_success` | Registered user, correct password → 200 with token |
| `test_login_wrong_password_401` | Wrong password → 401 with error_code AUTH_CREDENTIALS_INVALID |
| `test_login_nonexistent_email_401` | Unknown email → 401 |
| `test_protected_endpoint_without_token_401` | GET /api/users/me without Auth header → 401 |
| `test_protected_endpoint_with_bogus_token_401` | Garbage Bearer token → 401 |
| `test_get_me_with_valid_token` | Valid token → 200, user.display_name, is_active |
| `test_update_profile` | PUT /api/users/me → daily_study_hours, academic_level persisted |

### `tests/test_documents.py` — 10 tests

| Test | What it verifies |
|------|------------------|
| `test_upload_txt_success` | .txt upload → 201, correct filename, file_size_bytes, course_tag |
| `test_upload_md_success` | .md upload → 201 |
| `test_upload_pdf_success` | .pdf upload → 201 (header-only; real PDF parsing is L1 limitation) |
| `test_upload_unsupported_type_rejected` | .exe or similar → 400 with error_code DOC_INVALID_TYPE |
| `test_upload_no_file_422` | Missing file part → 400 or 422 |
| `test_list_documents_returns_only_my_own` | Two uploads → both show, all user_id match authenticated user |
| `test_delete_document` | Delete → 200 with deleted=True; subsequent GET → 404 |
| `test_delete_nonexistent_document_404` | Delete unknown id → 404 |
| `test_cannot_access_other_users_document` | User A uploads → User B tries GET → **403** (forbidden, not 404) |

### `tests/test_crud.py` — 12 tests

| Test | What it verifies |
|------|------------------|
| `test_generate_notes` | 201 with correct title/style, stub content present |
| `test_list_notes` | Creates 3 notes with different styles → list shows 3 |
| `test_generate_flashcards` | 201, card_count matches request, detail endpoint returns all cards |
| `test_flashcard_review_updates_box_and_date` | `remembered=True` → box++, next_review_date = today+3d; `remembered=False` → box drops |
| `test_generate_and_take_quiz` | Quiz generates 3 questions; attempt with all correct answers → 100% score, per_question_results populated |
| `test_quiz_attempt_updates_progress_dashboard` | Pre: avg_quiz_score=0; post attempt: avg_quiz_score=100 |
| `test_planner_upsert_and_tasks` | Upsert exam → returns plan with course_name, today's tasks accessible |
| `test_agent_tutor_stub` | Returns non-empty response + follow_up_question + conversation_id |
| `test_agent_skills_list` | Returns 6 skills including all expected names |
| `test_agent_logs_recorded` | After tutor call → `/api/logs/agent` total ≥ 1 |
| `test_user_data_isolated` | User A has 2 notes; User B has 1; each sees only their own; both progress dashboards are independent |

---

## Acceptance Criteria Mapping

Every test case is directly traceable to an acceptance criterion from Step 1:

| Step 1 AC | Covered by |
|-----------|-----------|
| AC-DM-01/02 | `test_upload_txt_success`, `test_upload_md_success` |
| AC-DM-03 | `test_list_documents_returns_only_my_own` |
| AC-DM-04 | `test_delete_document` |
| AC-DM-05 | — (metadata is returned in the response, not separately tested) |
| AC-NT-01/02 | `test_generate_notes` |
| AC-NT-05 | `test_generate_notes` verifies stub content is stored |
| AC-FC-01/02/03 | `test_generate_flashcards` |
| AC-FC-04/05 | `test_flashcard_review_updates_box_and_date` |
| AC-TP-01/04 | `test_generate_and_take_quiz` |
| AC-TP-05 | `test_generate_and_take_quiz` (per_question_results) |
| AC-TP-06 | `test_quiz_attempt_updates_progress_dashboard` |
| AC-SP-01/02 | `test_planner_upsert_and_tasks` |
| AC-PA-01/02 | `test_quiz_attempt_updates_progress_dashboard` |
| AC-TU-01 | `test_agent_tutor_stub` |
| AI-OR-04 | Not directly tested (intent classification is agent-internal in Step 3 — stub tutor handles it) |
| AI-SK-03 | `test_agent_skills_list` |
| Security NFRs | `test_protected_endpoint_*`, `test_cannot_access_other_users_document` |
| Usability NFRs | No automated coverage (would require integration/e2e tests) |

---

## Running the tests

```bash
cd backend
python -m pytest tests/ -v
# or with coverage (if pytest-cov installed):
python -m pytest tests/ --cov=app --cov-report=term-missing
```
