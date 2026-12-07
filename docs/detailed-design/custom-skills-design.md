# Custom AI Agent Skills — Detailed Design (Step 5)

**Project:** StudyX — AI-Powered Study Partner
**Scope:** Six study skills built on the Step 4 agent framework
**Status:** Implemented and tested (117 backend tests passing, 47 for Step 5)

---

## 1. Design goals

Step 4 delivered the agent pipeline, registries, providers, prompt manager,
response validator, student-scoped memory, and execution logging. Step 5 adds
academic capability **without replacing any of that machinery**:

1. Every skill subclasses the existing `BaseSkill`.
2. Every skill is registered in the existing `SkillRegistry`.
3. The existing `AgentOrchestrator`, `PromptManager`, `LLMProvider`,
   `ResponseValidator`, `MemoryManager`, and `agent_execution_logs` are reused.
4. No second orchestrator, registry, prompt system, or duplicate ORM models.
5. Student data is filtered by `user_id` at the data-access layer.

## 2. Shared execution contract

`BaseSkill` (unchanged, `app/agent/skill_registry.py`):

```python
class BaseSkill(ABC):
    name: str
    description: str
    supported_intents: tuple[str, ...]

    def validate_input(self, message: str) -> None: ...
    async def execute(self, context: SkillContext) -> SkillResult: ...
```

`SkillContext` was extended in a backward-compatible way for Step 5:

| Field | Purpose |
|---|---|
| `user_id` | Authenticated student; every DB call is scoped to it |
| `message` | Normalised student request |
| `intent` | Intent selected by the rule-based classifier |
| `request_id` | Returned in the API response so the answer can be traced to the originating request (not persisted in the execution log table) |
| `memory` | Student-scoped recalled `MemoryItem`s |
| `tools` | Existing `ToolRegistry` (available to future skills) |
| `prompts` | Existing `PromptManager` |
| `llm` | Configured provider (Mock or OpenAI-compatible) |
| `conversation_id` | Optional grouping id |
| `options` | Optional structured skill parameters from the API |
| `db` | **New:** student-scoped `AsyncSession` supplied by the orchestrator |

Every skill returns the existing `SkillResult`:

```python
SkillResult(
    text=...,              # student-facing markdown
    tools_used=[],         # registry names actually used
    source_refs=[...],     # memory/document references
    metadata={...},        # telemetry + structured artifacts (ids, scores)
    requires_sources=bool,
    warnings=[...],        # explicit fallback / assumption notices
)
```

The orchestrator validates the result with `ResponseValidator`, stores a
short student-scoped memory, and writes `agent_execution_logs`. Skills never
write logs themselves.

## 3. Prompt and fallback policy

- All LLM calls go through `PromptManager.build_prompt(...)`, so untrusted
  memory/document content stays inside the fenced `<<<CONTEXT>>>` block.
- Skill-specific instructions are passed as `extra_instructions`; business
  logic and prompt text remain separate.
- `LLM_PROVIDER=mock` is **deterministic fallback mode**. It is labelled in
  three places:
  1. the response starts with a "Fallback mode — no real AI model was used" banner,
  2. `SkillResult.warnings` contains an explicit warning,
  3. `metadata.fallback = True` and `provider = "mock"`.
- Skills that cannot honestly produce content without an LLM (homework
  solutions, quiz/flashcard generation from a bare topic, notes without
  material) raise `SkillUnavailableError` with guidance instead of inventing
  content.
- Deterministic extraction is used only where it is mechanically honest
  (quoting source sentences, key-term extraction, scheduling maths, grading).

## 4. The six skills

### 4.1 HomeworkHelperSkill — `homework_help`

| Aspect | Detail |
|---|---|
| File | `backend/app/agent/skills/homework_helper.py` |
| Inputs | Homework question in `message`; optional `options.hint_only` |
| LLM use | Yes — step-by-step coaching prompt |
| Output | Structured explanation; metadata: subject heuristic, hint mode, session id |
| Database | Inserts `homework_sessions` (best-effort, user-scoped) |
| Limitations | Subject detection is keyword-based, not semantic; no OCR/image input |

Behaviour:
- Detects hint-only requests (`"hint only"`, `"don't give me the answer"`, …).
- Prompt requires `Fact:` / `Assumption:` labels and forbids false "verified" claims.
- With MockProvider it returns a study checklist and **explicitly states that no
  worked solution was generated**.

### 4.2 AINotesSkill — `generate_notes`

| Aspect | Detail |
|---|---|
| File | `backend/app/agent/skills/ai_notes.py` |
| Inputs | `options.source_text`, `options.document_id`, or text after `:` in the message; optional `title`, `style`, `topic` |
| LLM use | Yes — markdown notes constrained to the source |
| Output | Title, key concepts, outline, summary, revision points; note id |
| Database | Inserts `notes` (`user_id`, `source_document_id`, `key_terms`, `topic_tags`) |
| Limitations | Requires 60+ characters of source; document chunks must already exist |

Mock mode builds a source-quoting outline (definitions detected via
`is/are/means/refers to`, key terms by frequency) and adds no outside facts.
Document access is user-scoped: another student's document id is rejected with
`AgentValidationError`.

### 4.3 FlashcardSkill — `generate_flashcards`

| Aspect | Detail |
|---|---|
| File | `backend/app/agent/skills/flashcards.py` |
| Inputs | Material (`source_text`, `notes_id`, `document_id`, or message), `count` (1–20), `difficulty` (easy/medium/hard), `action` = `generate` \| `list` \| `review` |
| LLM use | Yes for generation (JSON array of `front`/`back`) |
| Output | Saved set id, card count, card previews; list/review summaries |
| Database | Inserts `flashcard_sets` + `flashcards`; reads/updates cards for `list`/`review` |
| Limitations | Retrieval returns set metadata, not every card body, to avoid lazy-load issues |

- LLM output is parsed from plain/fenced JSON; unparseable output is a hard
  error, not silently replaced.
- Mock mode extracts cards from sentences ("What does the source say about
  `<term>`?") and labels the fallback.
- `review` applies the same SRS boxes/intervals as Step 3 (`1,3,7,14,30` days).

### 4.4 TestPrepSkill — `test_preparation`

| Aspect | Detail |
|---|---|
| File | `backend/app/agent/skills/test_prep.py` |
| Inputs | Material/topic, `count`, `difficulty`, `question_types`, or `action=submit` with `quiz_id` + `answers` |
| LLM use | Yes for generation (JSON array with type-specific fields) |
| Output | Quiz id, numbered questions with answers/explanations; on submit: score, per-question results, weak topics |
| Database | Inserts `quizzes`, `quiz_questions`, `quiz_attempts`; updates `learning_progress` (+10/−5 per question) |
| Limitations | Short answers are graded by keyword overlap (≥40%), labelled as such |

Grading rules:
- MCQ: accepts index, letter (`A`–`H`), or full option text.
- True/false: accepts `true/false`, `t/f`, `yes/no`.
- Short answer: token overlap with the reference answer.
- Cross-student quiz ids are rejected; attempts are always written for the
  authenticated student.

Fallback generation (Mock) creates cloze MCQs, source-quoted true/false items,
and short-answer items from real sentences, with a fallback banner.

### 4.5 StudyPlannerSkill — `create_study_plan`

| Aspect | Detail |
|---|---|
| File | `backend/app/agent/skills/study_planner.py` |
| Inputs | `subjects`, `goal`, `deadline` (ISO date, day count, or `"in N days"`), `daily_hours`, `difficulty`; actions `generate` \| `list` \| `complete_task` |
| LLM use | Optional rationale when a real provider is configured; otherwise deterministic |
| Output | Plan ids, horizon, daily budget, day-by-day task list, total task count |
| Database | Upserts `study_plans`, replaces and inserts `study_tasks`; marks tasks completed |
| Limitations | Horizon capped at 60 days; default assumptions (7 days, profile daily hours, "General Study") are reported as warnings |

Scheduling guarantees:
- Tasks are grouped per day and the sum of minutes **never exceeds**
  `daily_hours × 60`.
- Subjects are ordered earliest-deadline-first, then by difficulty.
- Every eligible subject gets a block each day where the budget allows.

### 4.6 ProgressAnalysisSkill — `analyze_progress`

| Aspect | Detail |
|---|---|
| File | `backend/app/agent/skills/progress_analysis.py` |
| Inputs | Natural-language request; no special options |
| LLM use | Optional 2–3 sentence coaching note only when a real provider is configured; all numbers are computed locally |
| Output | Composite indicator, topic mastery, quiz stats, task completion, flashcard reviews, recommendations |
| Database | Read-only: `learning_progress`, `quiz_attempts`, `study_tasks`, `flashcard_sets` |
| Limitations | No demo data; with zero records it returns an explicit "not enough data" report |

No values are estimated. If a metric has no underlying rows, the report says so
(`average quiz score = None` → "No quiz attempts recorded").

## 5. Intent routing

Added in `app/agent/skills/__init__.py`:

```python
registry.register(HomeworkHelperSkill())      # homework_help
registry.register(AINotesSkill())              # generate_notes
registry.register(FlashcardSkill())            # generate_flashcards
registry.register(TestPrepSkill())             # test_preparation
registry.register(StudyPlannerSkill())         # create_study_plan
registry.register(ProgressAnalysisSkill())     # analyze_progress
registry.register(GeneralQuestionSkill())      # general/tutor/document
```

`SkillRegistry.find_by_intent()` returns the first matching skill; the six new
intents have exactly one owner each, so ordering is unambiguous.

## 6. API surface

`POST /api/v1/agent/chat` now accepts an optional skill parameter object:

```json
{
  "message": "quiz me on photosynthesis",
  "conversation_id": null,
  "options": {
    "source_text": "Photosynthesis is the process ...",
    "count": 5,
    "difficulty": "medium",
    "question_types": ["multiple_choice", "true_false", "short_answer"]
  }
}
```

Authentication is still required (Bearer JWT). HTTP mapping is unchanged:
401 unauthenticated, 422 `AGENT_VALIDATION_ERROR`, 502
`AGENT_LLM_UNAVAILABLE`, 503 `AGENT_LLM_UNCONFIGURED`.

## 7. Error handling and data safety

| Situation | Behaviour |
|---|---|
| Empty/invalid message | `AgentValidationError` → HTTP 422 (or structured failure inside the orchestrator) |
| Missing skill for an intent | Existing `unsupported_intent` result |
| Skill cannot work honestly (mock + no source) | `SkillUnavailableError`, `success=false`, clear guidance |
| Provider network/timeout failure | `LLMProviderError` → HTTP 502, error logged with status `error` |
| Note/flashcard/quiz/plan persistence failure | Rollback, `AgentError`, no partial success claimed |
| Homework session persistence failure | Non-fatal: answer is returned with a warning |
| Progress analysis with no records | Explicit insufficient-data report; no invented numbers |

All persisted operations pass `user_id=context.user_id`. Reads for notes,
documents, cards, quizzes, and plans are filtered by that id, and cross-user
access raises `AgentValidationError`.

## 8. Extension points

- Add a **tool**: subclass `BaseTool`, register it in
  `build_default_orchestrator()`, and call `context.tools.execute(...)`.
- Add a **skill**: subclass `BaseSkill`, implement `execute()`, register it in
  `build_default_skill_registry()`.
- Add a **prompt**: `PromptManager.register_system_prompt(intent, text)`.
- Replace the **classifier**: implement `BaseIntentClassifier`.

No orchestrator changes are required for any of these.
