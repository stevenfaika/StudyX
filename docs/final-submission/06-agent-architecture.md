# 6. Agent Architecture
## 6.1 Role and Design Philosophy
The agent is StudyX's reasoning layer: a request-response orchestrator, not an
autonomous planner. One message is validated, classified into one intent,
dispatched to exactly one skill, validated, and logged. Open-ended loops were
rejected because they are difficult to bound, test, and explain. Validation,
classification, lookup, memory retrieval, prompt assembly, and response
validation are deterministic; only generation depends on a model. Unsupported
intents, invalid input, unavailable tools, and mock output are reported honestly.
## 6.2 The Nine-Stage Pipeline
| Stage | Implementation | Behaviour |
|---|---|---|
| 1. Validation | `_normalize_message` | Requires a string, trims whitespace, rejects empty input, and rejects messages over 5,000 characters. |
| 2. Classification | `RuleBasedIntentClassifier.classify` | Scores ordered keyword rules, returns the best intent, caps confidence at 0.95, and falls back to `general_question` at 0.20. |
| 3. Skill selection | `SkillRegistry.find_by_intent` | Returns the first skill declaring the intent; if none exists, returns an `unsupported_intent` result rather than raising. |
| 4. Memory retrieval | `MemoryManager.recall` | Returns at most five relevance-scored memories for the student and intent. Failure yields none and never blocks the answer; disabled personalisation yields none. |
| 5. Prompt composition | `PromptManager.build_prompt` | Combines a base system prompt, intent guidance, an optional profile, fenced reference context, the fenced message, and optional instructions. Retrieved content is data, never instruction. |
| 6. Skill execution | `BaseSkill.execute` | The skill calls tools and the provider, persists artefacts, and returns a `SkillResult` with text, tools used, source references, warnings, and metadata. |
| 7. Response validation | `ResponseValidator.validate` | Rejects missing or wrong-typed results, non-string or empty text, text over 20,000 characters, and required sources that are absent. |
| 8. Response | `AgentOrchestrator._result` | Returns success, request identifier, intent, skill, provider, text, tools used, duration, status, warnings, memory count, and personalisation state. |
| 9. Logging | `AgentLogRepository.record` | Writes intent, skill, status, duration, error, prompt, raw output, response summary, provider, model, and prompt version. A logging failure is swallowed. |
In the implementation, memory recall runs immediately after classification and
before skill resolution. The logical order is preserved because stages 3 and 4
are independent deterministic lookups. Prompt composition is delegated to the
selected skill.
## 6.3 Sequence Diagram
```mermaid
sequenceDiagram
    participant C as Student client
    participant R as FastAPI router
    participant O as AgentOrchestrator
    participant K as Intent classifier
    participant M as MemoryManager
    participant S as Selected skill
    participant T as ToolRegistry
    participant P as LLM provider
    participant V as ResponseValidator
    participant L as agent_execution_logs
    C->>R: POST /api/v1/agent/chat with bearer token
    R->>R: authenticate and validate schema
    R->>O: handle(db, user_id, message, options)
    O->>O: stage 1 normalise and bound message
    O->>K: stage 2 classify
    K-->>O: intent, confidence, keywords
    O->>M: stage 4 recall memories
    M-->>O: zero to five scoped items
    O->>O: stage 3 select skill by intent
    alt no supporting skill
        O->>L: log unsupported_intent
        O-->>R: failure with status
    else skill found
        O->>S: stage 6 execute with SkillContext
        S->>S: stage 5 compose prompt
        opt tool required
            S->>T: execute validated tool payload
            T-->>S: result or wrapped error
        end
        S->>P: generate with system and user prompt
        P-->>S: text, model, latency
        S-->>O: SkillResult
        O->>V: stage 7 validate
        alt validation fails
            O->>L: log invalid_response
            O-->>R: failure with status
        else validation passes
            O->>L: stage 9 log success
            O-->>R: stage 8 AgentResult
        end
    end
    R-->>C: AgentChatResponse JSON
```
## 6.4 Skill Registry and Skills
A skill subclasses `BaseSkill` and declares a name, description, supported
intents, an input check, and asynchronous `execute` returning a `SkillResult`.
Registration rejects empty names, duplicates, and skills with no supported
intent. Lookup by name is exact; lookup by intent returns the first registered
match. Metadata is exposed through `GET /api/v1/agent/skills`.

| Skill | Intent | Tools | Persists to |
|---|---|---|---|
| `HomeworkHelperSkill` | `homework_help` | calculator, document_search, web_search | `homework_sessions` |
| `AINotesSkill` | `generate_notes` | pdf_reader, document_search | `notes` |
| `FlashcardSkill` | `generate_flashcards` | pdf_reader, flashcard_tool | `flashcard_sets`, `flashcards` |
| `TestPrepSkill` | `test_preparation` | pdf_reader, quiz_generator | `quizzes`, `quiz_questions`, `quiz_attempts`, `learning_progress` |
| `StudyPlannerSkill` | `create_study_plan` | study_plan_tool | `study_plans`, `study_tasks` |
| `ProgressAnalysisSkill` | `analyze_progress` | progress_db | Read-only |
| `GeneralQuestionSkill` | `general_question`, `tutor_question`, `document_question` | None | None |
`GeneralQuestionSkill` is the deliberate fallback for tutoring and
document-grounded questions. It cites retrieved memories where present and labels
mock responses, but it is not a conversational tutor. The nine intents are
`homework_help`, `generate_notes`, `generate_flashcards`, `test_preparation`,
`tutor_question`, `create_study_plan`, `analyze_progress`, `document_question`,
and `general_question`. Classification is keyword-based and explicitly not an
LLM, so unusual phrasing may fall back to `general_question`.
## 6.5 Tool Registry and Tools
A tool subclasses `BaseTool` and declares a name, description, an optional
Pydantic schema, and a timeout. `ToolRegistry.execute` validates the payload,
runs the tool under `asyncio.wait_for`, logs status and duration, and wraps
unexpected failures without leaking internal text. It preserves
`SkillUnavailableError` so an actionable message reaches the student intact.

| Tool | Purpose | Security control |
|---|---|---|
| `pdf_reader` | Page-by-page PDF extraction. | Ownership check and upload-directory guard. |
| `document_search` | Keyword search across owned documents. | Owner-scoped; foreign identifiers return nothing. |
| `calculator` | Arithmetic, percentages, powers, safe functions. | AST whitelist; no `eval` or code execution. |
| `web_search` | Optional external search. | Reports unavailability instead of inventing results. |
| `flashcard_tool` | Flashcard and set operations. | Every query scoped by user identifier. |
| `quiz_generator` | Quiz generation and persistence. | User-scoped; mock output labelled. |
| `study_plan_tool` | Day-by-day plans within a budget. | User-scoped; duplicate task prevention. |
| `progress_db` | Real learning statistics. | Read-only and user-scoped. |
| `file_manager` | List, get, delete, validate documents. | Path-traversal and cross-user rejection. |
Tools are called only when needed. Retrieved PDF and web content is treated as
untrusted reference data inside the fenced prompt context.
## 6.6 Provider Abstraction
```python
class LLMProvider(ABC):
    name: str

    async def generate(self, *, prompt: str, system: str | None = None,
                       temperature: float = 0.2,
                       max_tokens: int | None = None) -> LLMResponse: ...
```
`LLMResponse` carries text, provider name, model name, and latency. The provider
is selected once per process from `LLM_PROVIDER`.

| Aspect | `MockProvider` | `OpenAICompatibleProvider` |
|---|---|---|
| Network and output | None; deterministic structured placeholders. | HTTP to the configured base; model-generated text. |
| Purpose | Offline development, reproducible tests, safe demonstration. | Real model use against any compatible endpoint. |
| Credentials and failure | None; cannot fail on network. | Key from environment, never logged; timeout or HTTP error raises `LLMProviderError`. |
| Default | Yes. | Only when explicitly configured. |
Under the mock provider, skills label their output and refuse to fabricate
topic-only academic content. No claim of real model quality is made.
## 6.7 Response Validation and Error Handling
Input validation rejects malformed messages and tool payloads. Execution
validation converts tool timeouts and provider failures into typed exceptions.
Output validation rejects missing or wrong-typed results, empty text, oversized
text, and missing required sources. Only a validated `SkillResult` is returned.
`AgentValidationError` becomes a 422 (`AGENT_VALIDATION_ERROR`);
`LLMConfigurationError` a 503 (`AGENT_LLM_UNCONFIGURED`); `LLMProviderError` a
502 (`AGENT_LLM_UNAVAILABLE`). Skill-level `AgentError` values become controlled
unsuccessful results. Unexpected exceptions are logged and returned as a generic
retry message. Memory handling is fail-open for the answer and fail-closed for
privacy.
## 6.8 Logging, Extensibility, and Limitations
Each request writes one `agent_execution_logs` row with the user identifier,
intent, skill, status, duration, error, prompt, raw provider output, response
summary, provider, model, and prompt version. This supports debugging, audit, and
routing inspection; the write is wrapped so a database failure cannot break a
response.
A new skill subclasses `BaseSkill`, implements `execute`, and is registered in
`build_default_skill_registry`; a new tool subclasses `BaseTool` and is registered
in the default orchestrator builder. Neither requires editing orchestrator logic.
The limitations are documented: classification is rule-based; tutoring is a
fallback rather than a dialogue; conversation turns are not persisted; retrieval
is lexical; the mock provider means model quality was not evaluated; and the
harness verifies structure, routing, persistence, and security, not accuracy.
