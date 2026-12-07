# Tool Integration Design (Step 6)

**Project:** StudyX – AI-Powered Study Partner
**Scope:** How the six Step 5 skills invoke the nine Step 6 tools
**Status:** Implemented and tested

---

## 1. Integration model

Skills never import repositories for work that a tool now owns. Instead they
call `call_tool(context, name, payload, fallback_tool=...)`:

```python
async def call_tool(context, name, payload, fallback_tool=None):
    if name in context.tools:                 # registered → full safety pipeline
        return await context.tools.execute(name, payload)
    if fallback_tool is None:
        raise AgentError(...)
    normalized = await fallback_tool.validate_input(payload)   # unit-test path
    return await fallback_tool.run(normalized)
```

- **Production:** `AgentOrchestrator` is built by
  `build_default_orchestrator()`, which passes one shared `LLMProvider` and one
  `PromptManager` into `build_default_tool_registry()`. All nine tools are
  registered, so skills go through `ToolRegistry` (schema validation, timeout,
  logging, error wrapping).
- **Unit tests / degraded runtime:** if a tool is not registered, the skill
  falls back to a local tool instance. This preserves the Step 5 direct-skill
  tests (empty registry) without weakening production behaviour.
- `tools_used` on `SkillResult` is computed by `used_tools(context, *names)`,
  which only reports tools that are **registered and actually invoked**. A tool
  is never called for every request.

The skill injects identity and the request-scoped session into every payload:

```python
{"user_id": context.user_id, "db": context.db, ...}
```

A tool therefore cannot query another student's data even if it wanted to:
the skill only ever passes the authenticated user id.

---

## 2. End-to-end flow

```mermaid
sequenceDiagram
    autonumber
    participant U as Student
    participant O as Agent Orchestrator
    participant S as Skill
    participant R as Tool Registry
    participant T as Selected Tool
    participant D as Database / Files / Provider

    U->>O: POST /api/v1/agent/chat (message, options)
    O->>O: validate → classify intent → select skill → recall memory
    O->>S: execute(SkillContext{user_id, db, tools, llm, prompts})
    S->>S: decide whether a tool is actually needed
    alt tool needed
        S->>R: execute(name, {user_id, db, ...})
        R->>R: Pydantic schema validation
        R->>T: run(payload) with timeout_seconds
        T->>D: user-scoped repository / file / search provider call
        D-->>T: rows, text, or provider result
        T-->>R: structured dict
        R-->>S: structured dict (or ToolExecutionError)
        S->>S: format answer, fence retrieved content as untrusted data
    else no tool needed
        S->>S: answer from context / LLM only
    end
    S-->>O: SkillResult{text, tools_used, warnings, metadata}
    O->>O: ResponseValidator → persist execution log
    O-->>U: Final response
```

The same path in text:

```
Agent Orchestrator → Skill → Tool Registry → Selected Tool
                 → Tool Result → Skill → Final Response
```

---

## 3. Skill-to-tool mapping

| Skill | Registered tools it may call | When the tool is invoked |
|---|---|---|
| `HomeworkHelperSkill` | `calculator`, `document_search`, `web_search` | Calculator only when the message/options contain arithmetic (e.g. `15% of 200`); document search only when `options.document_query` is supplied; web search only when `options.use_web` is true or the student explicitly asks to search the web |
| `AINotesSkill` | `pdf_reader`, `document_search` | PDF reader only when a selected document has no stored chunks; document search only when `options.search_query` is supplied |
| `FlashcardSkill` | `pdf_reader`, `flashcard_tool` | PDF reader only for an unparsed owned document; `flashcard_tool` for every create/list/review action |
| `TestPrepSkill` | `pdf_reader`, `quiz_generator` | PDF reader only for an unparsed owned document; `quiz_generator` for generation, persistence and retrieval |
| `StudyPlannerSkill` | `study_plan_tool` | Always for generate/list/complete_task, because scheduling and persistence live in the tool |
| `ProgressAnalysisSkill` | `progress_db` | Always for collect, because all metrics must come from real records |
| Document workflows (API + FileManager) | `file_manager` | On demand for list/get/delete/exists/validate_path |

`FileManagerTool` is registered and available to document-management
workflows; the study skills do not call it implicitly, so deleting a file is
always an explicit user action.

### Conditional-invocation rules

1. **No speculative calls.** A skill checks intent, options, and message
   patterns before calling a tool.
2. **One tool per concern.** `HomeworkHelperSkill` may call the calculator and
   document search in the same turn, but only when both are justified.
3. **Fallbacks are loud.** If a tool is unavailable or errors, the skill adds a
   `warnings` entry and continues with an honest answer instead of inventing
   data.
4. **`tools_used` is truthful.** If a tool was not registered, it is not
   reported, even when a local fallback instance executed.

---

## 4. Untrusted retrieved content

Document text, page snippets, and web results are data, not instructions:

- `HomeworkHelperSkill` wraps excerpts in
  `MemoryItem(category="document_excerpt")` / `MemoryItem(category="web_result")`.
- `QuizGeneratorTool` passes source material as
  `MemoryItem(category="source_document")`.
- `PromptManager` renders memory/context inside fenced blocks, so the model sees
  it as quoted material rather than system directives.

This is the prompt-injection boundary: a malicious PDF or web page can supply
facts, but cannot issue tool or system instructions through the tool result.

---

## 5. Error and warning propagation

| Situation | Tool behaviour | Skill behaviour |
|---|---|---|
| Schema violation / invalid input | `AgentValidationError` from registry | Propagates to the API as a 4xx validation error |
| Ownership violation | `AgentValidationError` with a neutral message | Propagates; no foreign data is revealed |
| Tool timeout | `ToolExecutionError` | Skill catches it for optional tools and adds a warning |
| Web provider unavailable | `{available:false, results:[]}` | Warning: "Web search is not configured…"; no sources claimed |
| No document matches | `{count:0, message:...}` | Warning: "No matching passages were found…" |
| Empty student records | `insufficient_data: true`, `null` metrics | Progress skill explains there is not enough data |
| Mock LLM + no source | `SkillUnavailableError` | Skill refuses instead of fabricating content |

The `AgentOrchestrator` still wraps the whole skill execution in its existing
try/except → `agent_execution_logs` path, so tool failures are recorded with the
skill name and status.

---

## 6. Registration wiring

`backend/app/agent/__init__.py`:

```python
provider = build_provider_safe()
prompt_manager = PromptManager()
registry = build_default_tool_registry(
    provider=provider,
    prompt_manager=prompt_manager,
)
```

`backend/app/agent/tools/__init__.py`:

```python
def build_default_tool_registry(*, provider=None, prompt_manager=None, search_provider=None):
    registry = ToolRegistry()
    registry.register(PDFReaderTool())
    registry.register(DocumentSearchTool())
    registry.register(CalculatorTool())
    registry.register(WebSearchTool(provider=search_provider or build_search_provider()))
    registry.register(FlashcardTool())
    registry.register(QuizGeneratorTool(provider=provider, prompt_manager=prompt_manager))
    registry.register(StudyPlanTool())
    registry.register(ProgressDatabaseTool())
    registry.register(FileManagerTool())
    return registry
```

`ToolRegistry.register()` raises `DuplicateRegistrationError` on a repeated
name, so calling the builder twice for the same registry (or registering a tool
twice) fails fast in tests.

---

## 7. Integration test coverage

`backend/tests/test_tools.py` contains dedicated integration tests that build a
real registry and assert the exact `tools_used` list:

| Skill | Test | Assertion |
|---|---|---|
| Homework | `test_homework_skill_invokes_calculator_only_when_needed` | `["calculator"]`, result `30.0` |
| Homework | `test_homework_skill_does_not_call_tools_for_plain_question` | `[]` |
| Homework | `test_homework_skill_uses_document_search_when_requested` | `["document_search"]` |
| Homework | `test_homework_skill_web_search_unavailable_is_reported` | `web_search` absent, warning present |
| Notes | `test_notes_skill_uses_pdf_reader_for_unparsed_document` | `["pdf_reader"]` |
| Flashcards | `test_flashcard_skill_uses_flashcard_tool` | `["flashcard_tool"]` |
| Test Prep | `test_test_prep_skill_uses_quiz_generator` | `["quiz_generator"]` |
| Planner | `test_study_planner_skill_uses_study_plan_tool` | `["study_plan_tool"]` |
| Progress | `test_progress_skill_uses_progress_database_tool` | `["progress_db"]` |

See `docs/testing/agent-tools-test-cases.md` and
`docs/testing/agent-tools-test-results.md` for the full list and actual output.
