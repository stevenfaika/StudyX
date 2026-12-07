# Bug Fix Log (Step 11)

Project: StudyX
Period: Step 11 system testing
Date: 2026-12-06 (Asia/Shanghai)

This log records issues found during Step 11, their root causes, fixes,
regression coverage, and verification. It also records findings that were
investigated and confirmed **not** to be defects, so that future testers do not
repeat the same analysis.

---

## BUG-11-001 — Tool execution replaced actionable error messages with a class name

| Field | Detail |
|---|---|
| Severity | Medium (usability / error transparency) |
| Component | `backend/app/agent/tool_registry.py` |
| Found by | Step 11 QA probe with a topic-only quiz request |
| Status | Fixed and verified |

### Symptom

With the deterministic MockProvider, sending a topic-only quiz request returned:

```
The 'test_prep' skill could not complete your request: Tool 'quiz_generator' failed: SkillUnavailableError
```

The note and flashcard skills returned clear guidance for the same situation,
but test preparation leaked an internal exception class name and lost the
actionable explanation written in `QuizGeneratorTool`.

### Root cause

`ToolRegistry.execute` handled `AgentValidationError` and `ToolExecutionError`
explicitly, then converted every other exception into:

```python
ToolExecutionError(f"Tool '{name}' failed: {exc.__class__.__name__}")
```

`SkillUnavailableError` is a sibling of `AgentError` and therefore lost its
message. This is deliberate for unexpected exceptions (it prevents internal
detail leakage), but wrong for exceptions whose message is written for the
student.

### Fix

Added a dedicated branch that re-raises `SkillUnavailableError` unchanged:

```python
except SkillUnavailableError:
    logger.warning("tool=%s status=unavailable", name)
    raise
```

The generic branch still masks unexpected exception text, preserving the
security property tested by `test_web_search_provider_error_is_wrapped_without_leaking_details`.

### Regression test

`backend/tests/test_tools.py::test_registry_preserves_intentional_tool_error_message`
asserts that the message is preserved and that the class name is absent.

### Verification

Before:

```
The 'test_prep' skill could not complete your request: Tool 'quiz_generator' failed: SkillUnavailableError
```

After:

```
The 'test_prep' skill could not complete your request: Quiz generation from a
topic alone needs a real LLM provider. With the deterministic MockProvider,
paste the study material (80+ characters) so questions can be extracted from it.
```

Recorded in `backend/reports/negative_paths_step11_after_fix.log`.

---

## BUG-11-002 — Regression introduced by the first fix attempt (provider text leakage)

| Field | Detail |
|---|---|
| Severity | High (would have leaked internal/provider text) |
| Component | `backend/app/agent/tool_registry.py` |
| Found by | Full backend pytest run after the first fix |
| Status | Fixed and verified |

### Symptom

The first attempt used a broad `except AgentError: raise`. Running the full
suite failed:

```
FAILED tests/test_tools.py::test_web_search_provider_error_is_wrapped_without_leaking_details
app.agent.exceptions.AgentError: provider exploded with a private token
1 failed, 205 passed
```

### Root cause

`AgentError` is the base class for every agent exception, including errors from
external providers. Passing all of them through would expose internal messages
(and potentially secrets) to students.

### Fix

Narrowed the branch to `SkillUnavailableError` only (see BUG-11-001). Other
agent errors continue to be wrapped by the registry with only the exception
class name.

### Verification

- Targeted run: `python -m pytest tests/test_tools.py -q -k registry` → 4 passed.
- Full run: `python -m pytest -q` → **206 passed**.
- No existing assertion was weakened or removed.

---

## Investigated and confirmed not to be defects

These looked like failures during testing but were caused by incorrect probe
expectations or deliberate design decisions. They are recorded for transparency.

### N-01 — `GET /api/v1/agent/skills` is reachable without a token

- Outcome: **By design.** It returns only skill names, descriptions, and
  supported intents — no user data. Tested: the response contains exactly
  `name`, `description`, `supported_intents`.
- Note: the older `/api/agent/skills` route is also public for the same reason.
- Risk: low (catalogue metadata only).

### N-02 — SQL-injection login attempt returned 422 instead of 401

- Request: `email="' OR '1'='1' --"`.
- Outcome: **Correct.** Pydantic email validation rejects the payload before
  authentication. It is rejected either way; 422 is an earlier, stricter
  defence.
- Follow-up: document search with `q="' OR 1=1 --"` returned 0 results with
  HTTP 200, confirming the ORM parameterises the query.

### N-03 — Document list search did not find text inside a `.txt` file

- Outcome: **By design.** The document-management search matches filename,
  course tag, and topic tags (the UI placeholder says so). Full-text content
  retrieval is the job of `DocumentSearchTool`, which operates on extracted
  chunks and was verified separately.
- No change made; the QA probe now searches by filename.

### N-04 — First harness run appeared slower than the previous day's run

- Outcome: **Machine load variance**, not a defect. Average scenario duration
  was 641.7 ms on the earlier run and 329.5 ms on the final run. Both are
  reported; neither is treated as a benchmark.

### N-05 — Port 5173 returned 404 for the Vite root page

- Outcome: **Environment conflict.** A non-Vite listener on `[::1]:5173`
  answered with 404/CORS headers. The actual Vite server worked on
  `127.0.0.1:5199` with `--host`. Live UI testing used 5199 and an explicit
  CORS allow-list. No application change was needed.

---

## Summary

| ID | Severity | Status |
|---|---|---|
| BUG-11-001 | Medium | Fixed, regression test added |
| BUG-11-002 | High (regression during fixing) | Fixed, full suite re-run |
| N-01 … N-05 | — | Not defects; documented |

No known functional defect remains open after the final backend suite
(206 passed), harness suite (59 passed / 1 skipped), frontend tests (39 passed),
build, live E2E (64 checks), and browser smoke tests.
