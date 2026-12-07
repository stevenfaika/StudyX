# Memory Test Results — Step 9

Executed on 2026-12-04. Every figure below is from a command run in this
session; nothing is projected.

Environment: Windows, PowerShell 5.1, Python 3.13, SQLite (aiosqlite),
pytest-asyncio, httpx. Test database: in-memory for pytest, a dedicated
`data/step8_e2e.db` for the live run (the Step 8 database, reused to prove the
migration is non-destructive).

---

## 1. Memory test module

```
python -m pytest tests/test_memory.py -q
12 passed, 13 warnings in 19.68s
```

Coverage map:

| Test | Covers |
|---|---|
| `test_create_retrieve_update_delete` | MEM-01…03, 05, 06 |
| `test_duplicate_and_sensitive_and_injection_rejected` | MEM-07, SEC-10…12 |
| `test_search_ranking_and_irrelevant_filtering` | MEM-03, PER-06 |
| `test_relevance_scores_extensible_contract` | MEM-10 |
| `test_memories_are_isolated_between_students` | SEC-01…03 |
| `test_personalization_toggle_controls_agent_context` | PER-02…05 |
| `test_memory_api_settings_and_clear` | MEM-08, 09, PER-01 |
| `test_planner_uses_profile_hours_and_real_weak_topics` | INT-02, 03 |
| `test_progress_analysis_uses_records_and_preferences` | INT-05, 06 |
| `test_progress_analysis_without_data_is_explicit` | INT-07 |
| `test_memory_retrieval_failure_does_not_break_the_agent` | INT-08 |
| `test_memory_rows_are_persisted_with_owner` | SEC-07 |

## 2. Full backend regression

```
python -m pytest tests -q
188 passed, 64 warnings in 100.26s
```

176 pre-existing tests from Steps 1–8 plus 12 new memory tests. Two intentional
adjustments to earlier tests:

1. `test_memory_is_isolated_per_user` used to rely on the orchestrator
   auto-saving each turn. Step 9 explicitly forbids that, so the test now seeds
   one memory per student through `MemoryManager.remember` and still asserts
   strict isolation. The privacy assertion is unchanged.
2. No other Step 1–8 test changed.

## 3. Live end-to-end (`tests/e2e_memory.py`)

```
python tests/e2e_memory.py
```

First run: **22 passed, 2 failed** — `memories_used` was `None` because the
uvicorn process had been started before the response schema gained the new
fields. After restarting the server:

```
SUMMARY: 24 passed, 0 failed, 24 checks
```

Selected evidence:

```
[PASS] personalization defaults to enabled
[PASS] add a study preference — status=201
[PASS] agent uses the relevant memory — memories_used=1 personalization=True
[PASS] disable personalization
[PASS] disabled personalization injects no memories — memories_used=0
[PASS] re-enable personalization
[PASS] list saved memories — total=1
[PASS] edit a memory
[PASS] duplicate memory rejected — status=409
[PASS] secret-like content rejected — status=400
[PASS] instruction-override memory rejected — status=400
[PASS] student B sees no memories of A
[PASS] student B cannot modify A's memory
[PASS] student B cannot delete A's memory
[PASS] clear requires confirmation — status=400
[PASS] clear all memories — deleted=2
[PASS] memory API requires authentication — status=401
```

This executes the required workflow in order: register/login as A → add a
preference → ask the AI → verify it is used → disable personalization → ask
again → verify it is not used → re-enable → view/edit/delete/clear → confirm B
cannot touch A's memories.

## 4. Migration audit

Started the backend against the Step 8 database (`data/step8_e2e.db`) and
inspected the schema afterwards:

```
agent_memories: id, user_id, category, source_type, source_id, content,
                 topic_tags, importance, created_at, memory_type, subject,
                 source, enabled, last_used_at, updated_at
user_profiles : id, user_id, daily_study_hours, academic_level, updated_at,
                 created_at, personalization_enabled
indexes       : ix_agent_memories_user_id,
                 ix_agent_memories_user_type,
                 ix_agent_memories_user_updated
```

Existing student rows remained readable; the E2E run continued using the same
database.

## 5. Frontend

```
npm run test
Test Files  9 passed (9)
     Tests  35 passed (35)
  Duration  134.96s
```

No existing frontend test changed. `npx tsc --noEmit` passes and the production
build succeeds:

```
dist/assets/index-*.css  37.72 kB (gzip 7.23)
dist/assets/index-*.js  832.24 kB (gzip 240.31)   ← Vite chunk-size advisory only
```

## 6. Browser verification of the memory UI

Performed against the production build (`dist/` on `http://127.0.0.1:5400`,
API on `http://127.0.0.1:8000`):

| Step | Result |
|---|---|
| Register a new account from `/register` | PASS — redirected to `/dashboard` |
| Open Settings | PASS — **Personalization & Memory** card visible, switch ON |
| Add "Prefers step-by-step explanations with worked examples." | PASS — memory created through the real API |
| Saved list | PASS — entry shown with `Learning Preference` badge, importance 3.5, saved date |
| Counter | PASS — `1/200` from `GET /api/v1/memory/settings` |
| Error banner | None |

No fake entries were seeded client-side; the row came from
`POST /api/v1/memory`.

## 7. Failures encountered and fixed during Step 9

| Failure | Cause | Fix |
|---|---|---|
| `ConstraintColumnNotFoundError: no column updated_at` on `agent_memories` | The new index referenced `updated_at`, but the model used `TimestampMixin` (created_at only) | Switched `AgentMemory` to `TimestampUpdateMixin` and added the column to the migration list |
| `UNIQUE constraint failed: user_profiles.user_id` in tests | `UserRepository.create` already creates the profile; the test added a second one | Tests now update the existing profile |
| `MissingGreenlet` when serializing a new/updated memory | `created_at`/`updated_at` are server-generated and unloaded after `flush()` | `await db.refresh(row)` in repository create and service update |
| `memories_used = None` in the live run | Server started before the schema change (no `--reload`) | Restarted uvicorn |
| Preference not retrieved for "Explain recursion" | "explain" is a stopword; a preference shares no content words with the request | Learning preferences are always eligible (max 2), while profile/interaction notes still require lexical overlap |
| `Analyze my study progress.` classified as general | Rule keywords are "my progress"/"mastery"/… | Tests use a message the real classifier recognises ("Show my progress."), not a classifier change |

## 8. Known limitations confirmed

- Lexical retrieval only (no synonym/embedding matching yet).
- At most 2 preferences and 2 context memories are injected per request.
- Derived progress memory is computed per request and therefore is not shown in
  the Settings memory list.
- A memory read failure is logged and yields no personalization for that
  request rather than an error banner.
- Mock LLM remains the default, so answers are deterministic; memory influence
  is observable in `memories_used`, skill context and prompt construction.
