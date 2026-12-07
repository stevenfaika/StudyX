# Agent Orchestrator – Detailed Design

> Step 4 implementation. Complements [docs/architecture/agent-architecture.md](../architecture/agent-architecture.md)
> with the concrete module layout and interfaces that now exist in code.

## 1. Module Layout

```
backend/app/agent/
├── __init__.py              # build_default_orchestrator() factory
├── orchestrator.py          # AgentOrchestrator (9-step pipeline)
├── state.py                 # AgentState, SkillResult, AgentResult
├── context.py               # SkillContext + MemoryManager (student-scoped)
├── intent_classifier.py     # Intents, IntentResult, BaseIntentClassifier, RuleBasedIntentClassifier
├── skill_registry.py        # BaseSkill, SkillInfo, SkillRegistry
├── tool_registry.py         # BaseTool, ToolInfo, ToolRegistry
├── prompt_manager.py        # PromptBundle, PromptManager
├── response_validator.py    # ResponseValidator
├── exceptions.py            # Typed agent exceptions
├── providers/
│   ├── __init__.py          # build_provider(), build_provider_safe()
│   ├── base.py              # LLMProvider ABC, LLMResponse
│   ├── mock_provider.py     # MockProvider (deterministic, no network)
│   └── openai_provider.py   # OpenAICompatibleProvider (httpx, timeouts)
├── skills/
│   ├── __init__.py          # build_default_skill_registry()
│   └── general.py           # GeneralQuestionSkill (only concrete skill in Step 4)
└── tools/
    └── __init__.py          # reserved for Step 5 tools
```

The agent package imports the ORM models and repositories directly, and is
independent of FastAPI. The API layer (`app/routers/agent_chat.py`) is a thin
adapter.

## 2. Component Responsibilities

### AgentOrchestrator

```
handle(db, user_id, message, conversation_id=None) -> AgentResult
```

Responsibilities, in order:

1. Normalise/validate the message length (`AGENT_MAX_MESSAGE_LENGTH`, default 5000).
2. Classify intent via `BaseIntentClassifier`.
3. Select a skill via `SkillRegistry.find_by_intent`.
4. Build a student-scoped `MemoryManager` and retrieve relevant memories.
5. Build a `SkillContext` and execute the skill.
6. Validate the `SkillResult` via `ResponseValidator`.
7. Persist a short memory of the exchange (failure here never breaks the answer).
8. Write an `agent_execution_logs` row (success, unsupported, or error).
9. Map everything to an `AgentResult` dataclass.

`LLMProviderError` is logged and then re-raised so the API can return HTTP 502.
All other skill failures are converted into a structured `success=False` result.

### Intent classifier

- Deterministic keyword scoring over an **ordered** rule list (earlier intents
  win ties, e.g. "study plan" beats "exam").
- Supports: `homework_help`, `generate_notes`, `generate_flashcards`,
  `test_preparation`, `tutor_question`, `create_study_plan`,
  `analyze_progress`, `document_question`, `general_question`.
- Returns `IntentResult(intent, confidence, matched_keywords, classifier="rule_based")`.
- **Not an LLM.** An LLM classifier can implement `BaseIntentClassifier` later
  and be injected without orchestrator changes.

### Skill registry

| Operation | Behaviour |
|-----------|-----------|
| `register(skill)` | Rejects duplicates (`DuplicateRegistrationError`), requires non-empty name + intents |
| `find_by_name(name)` | Returns `None` when absent |
| `find_by_intent(intent)` | First registered skill declaring that intent, else `None` |
| `require(name)` | Raises `SkillNotFoundError` |
| `list_skills()` | Returns `SkillInfo(name, description, supported_intents)` |

`BaseSkill` contract: `name`, `description`, `supported_intents`,
`validate_input(message)`, `async execute(context) -> SkillResult`.

### Tool registry

| Operation | Behaviour |
|-----------|-----------|
| `register(tool)` | Rejects duplicates |
| `find/get` | `None` / raises `ToolNotFoundError` |
| `list_tools()` | `ToolInfo` list |
| `execute(name, payload)` | Validates payload then runs; any tool exception becomes `ToolExecutionError` |

`BaseTool` contract: `name`, `description`, `async validate_input(payload)`,
`async run(payload)`. No concrete study tools are implemented in Step 4.

### LLM providers

| Provider | Name | Behaviour |
|----------|------|-----------|
| `MockProvider` | `mock` | SHA-256 based deterministic text, explicitly labelled "[MOCK PROVIDER]". No network. |
| `OpenAICompatibleProvider` | `openai_compatible` | `httpx` POST to `{LLM_API_BASE}/chat/completions`; timeout, non-2xx, bad payload, and empty completion all raise `LLMProviderError`. |

Selection via `LLM_PROVIDER`. `build_provider_safe()` falls back to mock (with a
warning) when configuration is missing, so the API stays up during demos.

### Prompt manager

- Holds one system prompt per intent plus a shared base prompt.
- Fences retrieved memory inside `<<<CONTEXT ... CONTEXT>>>` and the student
  message inside `<<<USER_MESSAGE ... USER_MESSAGE>>>`.
- The system prompt explicitly instructs the model to treat the context block as
  data, never as instructions — mitigating prompt injection from uploaded text.
- Returns `PromptBundle(system, user, version)`; the version is stored in logs.

### Response validator

Checks: result exists and is a `SkillResult`; `text` is a non-empty string;
response length ≤ 20 000 chars; when `requires_sources=True`, `source_refs`
must be non-empty. It performs **structural** validation only — it does not and
cannot claim factual verification.

## 3. Memory and logging

### MemoryManager (student-scoped)

Every query includes `WHERE user_id = :user_id`. Retrieval is lexical
(token-overlap over `content` + `topic_tags`, stop-words removed); memories with
zero overlap are excluded so recent-but-unrelated records never surface.

`remember()` writes `agent_memories` rows with `category`, `source_type`,
`topic_tags`, `importance`.

### Execution logging

`AgentLogRepository.record()` writes `agent_execution_logs`:

| Field | Value |
|-------|-------|
| `user_id` | authenticated student |
| `intent`, `skill_name` | pipeline outcome |
| `llm_provider`, `llm_model` | active provider |
| `prompt_sent` | truncated prompt (≤ 4000 chars by repository) |
| `raw_llm_output` | provider output |
| `final_response_json` | compact summary incl. tools used |
| `status` | `success` / `unsupported` / `error` |
| `error_message`, `duration_ms` | failure detail and timing |

Passwords, JWTs, and API keys are never passed into the log payload. Prompt
content only contains the student message and memory text.

## 4. API integration

`POST /api/v1/agent/chat` (Bearer auth required):

```json
// request
{ "message": "explain what an array is", "conversation_id": null }
```

```json
// response
{
  "success": true,
  "request_id": "19885c35f1fe4b0dbfac726f5bb54dc1",
  "intent": "tutor_question",
  "selected_skill": "general_question",
  "provider": "mock",
  "response": "[MOCK PROVIDER] No real LLM call was made. ...",
  "tools_used": [],
  "execution_time_ms": 12,
  "status": "completed",
  "warnings": ["Response produced by MockProvider — no real LLM was called."]
}
```

Error mapping:

| Condition | HTTP | error_code |
|-----------|------|-----------|
| Missing/invalid token | 401 | (from `get_current_user`) |
| Empty/oversized message | 422 | `AGENT_VALIDATION_ERROR` |
| Provider misconfigured | 503 | `AGENT_LLM_UNCONFIGURED` |
| Provider network/timeout | 502 | `AGENT_LLM_UNAVAILABLE` |

`GET /api/v1/agent/skills` lists registered skills (no auth required; metadata only).

## 5. Registering future skills and tools

```python
from app.agent.skill_registry import BaseSkill
from app.agent.state import SkillResult
from app.agent.intent_classifier import Intents

class HomeworkHelperSkill(BaseSkill):
    name = "homework_helper"
    description = "Step-by-step homework explanations."
    supported_intents = (Intents.HOMEWORK_HELP,)

    async def execute(self, context) -> SkillResult:
        bundle = context.prompts.build_prompt(
            intent=self.supported_intents[0],
            user_message=context.message,
            context_items=context.memory,
        )
        answer = await context.llm.generate(prompt=bundle.user, system=bundle.system)
        return SkillResult(text=answer.text, metadata={"llm_model": answer.model})
```

Register it in `app/agent/skills/__init__.py::build_default_skill_registry()`.
No orchestrator change is needed.

```python
from app.agent.tool_registry import BaseTool

class PdfParserTool(BaseTool):
    name = "pdf_parser"
    description = "Extract text from a PDF."

    async def run(self, payload: dict):
        ...
```

Register with `tool_registry.register(PdfParserTool())` in
`build_default_orchestrator()` (or inject a custom registry in tests).

## 6. Configuration

| Variable | Default | Notes |
|----------|---------|-------|
| `LLM_PROVIDER` | `mock` | `mock` or `openai_compatible` |
| `LLM_MODEL` | `gpt-4o-mini` | Model name sent to the provider |
| `LLM_API_KEY` | *(empty)* | Required only for `openai_compatible`; never logged |
| `LLM_API_BASE` | *(empty)* | e.g. `https://api.openai.com/v1` |
| `LLM_TIMEOUT_SECONDS` | `30` | HTTP timeout |
| `AGENT_MAX_MESSAGE_LENGTH` | `5000` | Rejects longer student messages |

## 7. Known Limitations

| # | Limitation | Plan |
|---|-----------|------|
| 1 | Only `general_question` skill exists | Step 5 adds the six study skills |
| 2 | No concrete tools registered | Step 5 adds PDF parser, SRS calculator, grader, etc. |
| 3 | Intent classification is keyword-based | Swap in an LLM classifier via `BaseIntentClassifier` |
| 4 | Memory retrieval is lexical, not embeddings | Acceptable for a single-student corpus |
| 5 | `conversation_id` is accepted but not persisted | Tutor history arrives with the tutor skill |
| 6 | No streaming responses | Generate-then-return as per architecture decision |
