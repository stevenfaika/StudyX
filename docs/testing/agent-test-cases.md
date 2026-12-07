# Agent Test Cases (Step 4)

All tests live in `backend/tests/test_agent.py` and use `MockProvider` — no paid
API key is required.

## Fixtures

- `db_session` — isolated in-memory SQLite engine per test
- `client` — httpx `AsyncClient` with `get_db` overridden
- `auth_headers` — unique registered + logged-in user per test

## 1. Intent classification (10 cases)

| # | Message | Expected intent |
|---|---------|-----------------|
| 1 | "help me solve this derivative problem" | `homework_help` |
| 2 | "summarize chapter 4 into study notes" | `generate_notes` |
| 3 | "make flashcards for cell biology" | `generate_flashcards` |
| 4 | "quiz me on chapter 2" | `test_preparation` |
| 5 | "create a study plan for my finals" | `create_study_plan` |
| 6 | "how am i doing in biology" | `analyze_progress` |
| 7 | "according to the document, what is the thesis?" | `document_question` |
| 8 | "explain gradient descent simply" | `tutor_question` |
| 9 | "what is the capital of France?" | `general_question` (fallback) |
| 10 | `"   "` (blank) | `general_question`, confidence 0.0 |

Each also asserts `classifier == "rule_based"` so the implementation is never
mistaken for an LLM.

## 2. Skill registry (3 cases)

| Test | Asserts |
|------|---------|
| `test_skill_registration_and_lookup` | register, find_by_name, find_by_intent, unknown intent → None, list length |
| `test_duplicate_skill_registration_prevented` | second registration raises `DuplicateRegistrationError` |
| `test_unknown_skill_handled_safely` | `find_by_name` → None; `require` raises `SkillNotFoundError` |

## 3. Tool registry (4 cases)

| Test | Asserts |
|------|---------|
| `test_tool_registration_and_listing` | register + list + duplicate rejection |
| `test_tool_execution_success` | `execute("echo", {"text": ...})` returns payload |
| `test_tool_missing_and_failure_handling` | missing → `ToolNotFoundError`; raising tool → `ToolExecutionError` |
| `test_tool_input_validation_rejects_non_dict` | list payload → `AgentValidationError` |

## 4. LLM providers (2 cases)

| Test | Asserts |
|------|---------|
| `test_mock_provider_is_deterministic` | identical input → identical output; provider `mock`; text contains "[MOCK PROVIDER]" and "No real LLM call was made" |
| `test_mock_provider_canned_response` | canned map overrides stub text |

## 5. Prompt manager (2 cases)

| Test | Asserts |
|------|---------|
| `test_prompt_manager_builds_fenced_prompt` | system has StudyX guidance; user prompt fences `USER_MESSAGE` and `REFERENCE CONTEXT`; memory content appears in user prompt but **not** in system prompt |
| `test_prompt_manager_rejects_empty_message` | blank message → `PromptBuildError` |

## 6. Response validation (3 cases)

| Test | Asserts |
|------|---------|
| `test_response_validator_accepts_valid_result` | text is trimmed and returned |
| `test_response_validator_rejects_bad_results` | None, empty text, and non-`SkillResult` all raise `AgentResponseValidationError` |
| `test_response_validator_requires_sources_when_flagged` | `requires_sources` without refs raises; with `source_refs` passes |

## 7. Orchestrator execution (5 cases)

| Test | Asserts |
|------|---------|
| `test_orchestrator_complete_execution` | success, status `completed`, intent `tutor_question`, skill `general_question`, provider `mock`, non-empty response, 32-char request id |
| `test_orchestrator_records_tools_used` | custom skill + EchoTool → `tools_used == ["echo"]`, response from tool |
| `test_unknown_intent_returns_unsupported` | flashcard request with only the general skill → `unsupported_intent`, no skill selected |
| `test_provider_error_is_logged_and_raised` | failing provider raises `LLMProviderError`; exactly one log row with status `error` |
| `test_empty_message_rejected_by_orchestrator` | blank message → `AgentValidationError` |

## 8. Execution logging (1 case)

`test_execution_log_content` — after a successful call the log row has the right
intent, skill, status `success`, provider `mock`, non-negative duration, a
`prompt_sent` containing `USER_MESSAGE`, and raw output containing
"[MOCK PROVIDER]".

## 9. Memory isolation (1 case)

`test_memory_is_isolated_per_user` — two students each send a message; user A's
`recall("potato")` returns only A's memories, user B's returns none, and the raw
`agent_memories` table contains only the two owners' ids.

## 10. API integration (4 cases)

| Test | Asserts |
|------|---------|
| `test_agent_chat_endpoint_requires_auth` | no token → 401 |
| `test_agent_chat_endpoint_success` | 200 with full response schema, provider `mock`, intent `tutor_question` |
| `test_agent_chat_endpoint_validates_empty_message` | empty message → 422 |
| `test_agent_skills_endpoint` | `GET /api/v1/agent/skills` lists `general_question` |

**Total: 35 agent test cases.**
