# Agent Tools Test Results (Step 6)

**Executed:** 2026-12-01
**Environment:** Windows, Python 3.13.12, pytest 8.3.3, pytest-asyncio 0.24
**Database:** SQLite in-memory per test (`sqlite+aiosqlite:///:memory:`)
**PDF engine:** PyMuPDF 2.1 (real PDFs generated locally)
**LLM provider:** `MockProvider` (deterministic) + local `ScriptedProvider`
**Web search:** local provider doubles only — no network calls, no API keys
**Filesystem:** real files under `backend/uploads/<user_id>/`, removed after each test

---

## 1. Step 6 tool test module

Command:

```bash
cd backend
python -m pytest tests/test_tools.py -q
```

Actual output:

```
...........................................................              [100%]
59 passed in 19.66s
```

Result: **59 passed, 0 failed, 0 skipped, 0 errors.**

Interpretation:

- All nine tools are registered exactly once; duplicate registration is rejected.
- Calculator rejects code execution and division by zero while evaluating
  arithmetic, percentages, powers, and `sqrt`.
- PDF extraction returns page numbers, detects blank/scanned PDFs, and rejects
  foreign documents, traversal paths, and non-PDF files.
- Document search returns snippets for the owner and nothing for another student.
- Flashcard, quiz, study-plan, progress, and file-manager operations persist to
  the real in-memory schema and are strictly user-scoped.
- Web search returns a clear unavailability result (empty list) instead of
  fabricated results, and provider failures do not leak internal text.
- The registry enforces schema validation and per-tool timeouts.
- Skill integration asserts the exact `tools_used` list for all six skills,
  including "no tool called" for a plain homework question.

## 2. Full backend regression suite

Command:

```bash
python -m pytest tests/ -q
```

Actual output:

```
........................................................................ [ 40%]
........................................................................ [ 81%]
................................                                         [100%]
============================== warnings summary ===============================
tests/test_agent.py: 2 warnings
tests/test_auth.py: 2 warnings
tests/test_crud.py: 32 warnings
tests/test_documents.py: 14 warnings
tests/test_skills.py: 1 warning
  C:\Users\Steven\AppData\Local\Programs\Python\Python313\Lib\site-packages\jose\jwt.py:311: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = timegm(datetime.utcnow().utctimetuple())

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
176 passed, 51 warnings in 61.23s (0:01:01)
```

| Test file | Tests | Result |
|---|---|---|
| `tests/test_health.py` | 4 | passed |
| `tests/test_auth.py` | 11 | passed |
| `tests/test_documents.py` | 10 | passed |
| `tests/test_crud.py` | 12 | passed |
| `tests/test_agent.py` | 35 | passed |
| `tests/test_skills.py` | 47 | passed |
| `tests/test_tools.py` | 59 | passed |
| **Total** | **176** | **passed** |

No existing Step 3/4/5 test regressed. The 51 warnings are the pre-existing
upstream `python-jose` `datetime.utcnow()` deprecation notices.

## 3. Fixes made during test execution

Three real failures appeared on the first run and were fixed:

| Failure | Cause | Fix |
|---|---|---|
| `test_quiz_generator_mock_refuses_topic_only` — `NameError: db_session` | Test function omitted the `db_session` fixture argument | Added `db_session` parameter |
| `test_progress_tool_is_isolated_and_supports_actions` — `AttributeError: 'QuizAttempt' has no attribute 'completed_at'` | `quiz_attempts` uses `TimestampMixin` (`created_at`), not `completed_at` | `progress_db` now reports `attempt.created_at` |
| `test_registry_enforces_timeout` — did not raise | Test double used the default 10 s timeout | `SlowTool.timeout_seconds = 0.01` |

After these fixes, both commands above passed with no further changes.

## 4. Not tested automatically

- Real Tavily web-search network calls (require a paid key; deliberately excluded).
- OCR of scanned PDFs (not implemented).
- A live OpenAI-compatible provider (the Step 4 tests cover the transport with
  local doubles; Step 6 uses `ScriptedProvider`).
- Frontend integration (frontend is out of scope until a later step).

## 5. How to reproduce

```bash
cd backend
pip install -r requirements.txt     # includes pymupdf==2.1
python -m pytest tests/test_tools.py -q
python -m pytest tests/ -q
```
