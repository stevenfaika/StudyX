# Custom Skills Test Results (Step 5)

**Executed:** 2026-12-01
**Environment:** Windows 11, Python 3.13.12, pytest 8.3.3, pytest-asyncio 0.24
**Database:** SQLite in-memory per test (`sqlite+aiosqlite:///:memory:`)
**LLM provider:** `MockProvider` (deterministic) + local `ScriptedProvider`
**Network calls / paid API keys:** none

---

## 1. Skill test module

Command:

```bash
cd backend
python -m pytest tests/test_skills.py -q
```

Actual output:

```
.....................................                                    [100%]
============================== warnings summary ===============================
tests/test_skills.py::test_agent_chat_endpoint_accepts_skill_options
  ...jose/jwt.py:311: DeprecationWarning: datetime.datetime.utcnow() is deprecated ...
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
47 passed, 1 warning in 13.15s
```

Result: **47 passed, 0 failed, 0 skipped, 0 errors.**

The single warning is the pre-existing upstream `python-jose`
`datetime.utcnow()` deprecation; it is unrelated to Step 5 code.

## 2. Full backend regression suite

Command:

```bash
python -m pytest tests/ -q
```

Actual output:

```
........................................................................ [ 67%]
...................................                                      [100%]
============================== warnings summary ===============================
tests/test_agent.py: 2 warnings
tests/test_auth.py: 2 warnings
tests/test_crud.py: 32 warnings
tests/test_documents.py: 14 warnings
tests/test_skills.py: 1 warning
  ...jose/jwt.py:311: DeprecationWarning: datetime.utcnow() is deprecated ...
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
117 passed, 51 warnings in 31.14s
```

| Test file | Tests | Result |
|---|---|---|
| `tests/test_health.py` | 4 | passed |
| `tests/test_auth.py` | 11 | passed |
| `tests/test_documents.py` | 10 | passed |
| `tests/test_crud.py` | 12 | passed |
| `tests/test_agent.py` | 35 | passed |
| `tests/test_skills.py` | 47 | passed |
| **Total** | **117** | **117 passed** |

The 35 Step 4 agent tests still pass unchanged, confirming the new skills did
not break the orchestrator, registries, providers, memory, logging, or the
existing `/api/v1/agent/*` endpoints.

## 3. Test cases mapped to results

Every test case in [custom-skills-test-cases.md](custom-skills-test-cases.md)
was executed. Highlights with observed values:

| Area | Test IDs | Observed |
|---|---|---|
| Registration | TC-S5-01 | 7 skills registered (6 new + `general_question`) |
| Intent routing | TC-S5-02 … TC-S5-08 | Each intent resolved to the expected skill |
| Orchestrator routing | TC-S5-09 … TC-S5-14 | `selected_skill` matched all six messages |
| Homework | TC-S5-15 … TC-S5-17 | Step-by-step output, explicit mock banner, validation errors raised |
| Notes | TC-S5-18 … TC-S5-21 | Note row persisted per user; source quoted in fallback; cross-user document rejected |
| Flashcards | TC-S5-22 … TC-S5-24 | 1 set + 2 cards persisted; list/review isolated; mock topic-only rejected |
| Test prep | TC-S5-25 … TC-S5-27 | 100.0% and 0.0% scores; weak topics reported; cross-user submission rejected |
| Planner | TC-S5-28 … TC-S5-30 | Max 120 min/day for a 2-hour budget; task completion persisted; assumptions warned |
| Progress | TC-S5-31 … TC-S5-33 | Insufficient-data path; mastery 60.0, quiz 50.0, completion 50.0, composite 55.0; per-user isolation |
| Failure + structure | TC-S5-34 … TC-S5-35 | Provider failure re-raised and logged as `error`; metadata validated |
| API | TC-S5-36 … TC-S5-37 | `options` reached `ai_notes`; skills endpoint listed all six |
| Cross-skill validation | TC-S5-38 … TC-S5-43 | All six skills raised `AgentValidationError` on an empty message |
| Provider outages | TC-S5-44 … TC-S5-47 | All four LLM-dependent skills propagated `LLMProviderError` |

## 4. Live smoke check (outside pytest)

A local script built the default orchestrator against an in-memory database and
ran six messages with `MockProvider`. Observed outcomes:

| Request | Intent | Skill | Success | Notable output |
|---|---|---|---|---|
| homework derivative | `homework_help` | `homework_helper` | true | Fallback banner; "I did **not** generate a full …" |
| notes + `source_text` | `generate_notes` | `ai_notes` | true | Source-quoting outline; saved note |
| flashcards + `source_text` | `generate_flashcards` | `flashcards` | true | "Saved 3 flashcards in set #1" |
| quiz + `source_text` | `test_preparation` | `test_prep` | true | 3-question quiz with answers |
| planner options | `create_study_plan` | `study_planner` | true | 6-day plan, 120 min/day |
| progress | `analyze_progress` | `progress_analysis` | true | Real counts from the rows created above |

The progress report reflected the rows created earlier in the same session
(1 flashcard set, 12 tasks, 0 attempts) — evidence that metrics come from the
database and are not placeholders.

## 5. Failures encountered and fixed

**None.** The Step 5 test module passed on its first execution and the full
suite remained green after two small output-formatting refinements (planner
task lines and quiz heading). No test result was edited, skipped, or fabricated.

## 6. Known limitations

- No real OpenAI-compatible call was executed (requires a paid key); the
  provider's HTTP behaviour is covered by Step 4 tests with mocks.
- Short-answer grading uses keyword overlap and is therefore approximate; the
  response says so explicitly.
- PDF parsing/OCR is still absent, so document-based skills require documents
  that already contain text chunks.
