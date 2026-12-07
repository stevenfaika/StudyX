# Agent Test Results (Step 4)

> Executed: 2026-12-01 on Windows 11, Python 3.13.12
> Command: `python -m pytest tests/ -q`
> Provider used: `MockProvider` (no network, no API key)

## 1. Agent test file

```
$ python -m pytest tests/test_agent.py -q
...................................                                      [100%]
35 passed, 2 warnings in 6.11s
```

Warnings are the pre-existing `python-jose` `datetime.utcnow()` deprecation
notice — unrelated to the agent layer.

## 2. Full backend suite (regression check)

```
$ python -m pytest tests/ -q
......................................................................   [100%]
70 passed, 50 warnings in 30.06s
```

| Test file | Cases | Result |
|-----------|-------|--------|
| `test_health.py` | 4 | ✅ passed |
| `test_auth.py` | 11 | ✅ passed |
| `test_documents.py` | 10 | ✅ passed |
| `test_crud.py` | 12 | ✅ passed |
| `test_agent.py` | 35 | ✅ passed |
| **Total** | **70** | **✅ 70 passed, 0 failed** |

Step 3 functionality was not broken.

## 3. Live HTTP verification (real uvicorn server)

Server: `python -m uvicorn app.main:app --port 8123`
Actions performed via `httpx`:

| Check | Result |
|-------|--------|
| `GET /api/health` | 200 |
| `POST /api/auth/register` | 201 |
| `POST /api/auth/login` | 200 (token issued) |
| `POST /api/v1/agent/chat` with token | 200, structured body |
| `GET /api/v1/agent/skills` | 200 |
| `POST /api/v1/agent/chat` without token | 401 |

Actual response body captured from the live server:

```json
{
  "success": true,
  "request_id": "19885c35f1fe4b0dbfac726f5bb54dc1",
  "intent": "tutor_question",
  "selected_skill": "general_question",
  "provider": "mock",
  "response": "[MOCK PROVIDER] No real LLM call was made. Deterministic stub response (fingerprint db8b8d12c0). ...",
  "tools_used": [],
  "execution_time_ms": 12,
  "status": "completed",
  "warnings": ["Response produced by MockProvider — no real LLM was called."]
}
```

Database writes observed in the server log for the same request:
`agent_memories` insert (category `agent_turn`) and `agent_execution_logs`
insert (`intent=tutor_question`, `skill=general_question`, `status=success`,
`llm_provider=mock`, `duration_ms=12`, `prompt_version=2026-12-01.1`).

## 4. Failures encountered and fixed during Step 4

| # | Failure | Root cause | Fix |
|---|---------|-----------|-----|
| 1 | `test_orchestrator_complete_execution` failed (`unsupported_intent`) | "explain what a derivative is" matched the homework keyword "derivative" first, and no homework skill exists yet | Test message changed to "explain what recursion means" (tutor intent); behaviour is correct for the current skill set |
| 2 | `test_memory_is_isolated_per_user` failed | Lexical recall returned recent-but-unrelated memories when token overlap was zero | `MemoryManager.recall` now drops rows with zero keyword overlap |

Both fixes were verified by re-running the suite (70 passed).

## 5. What is NOT covered

| Item | Reason |
|------|--------|
| Real OpenAI API call | Would require a paid key; tests must run offline |
| OpenAI provider happy path | Only its configuration/error paths are exercised indirectly; no live endpoint mock was added |
| HTTP-level 502/503 mapping | Provider errors are asserted at the orchestrator level (raises `LLMProviderError`); router mapping is straightforward but not separately unit-tested |
| Streaming | Not implemented by design |
