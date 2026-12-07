# Agent Tools Detailed Design (Step 6)

**Project:** StudyX – AI-Powered Study Partner
**Scope:** Nine concrete agent tools under `backend/app/agent/tools/`
**Status:** Implemented and tested (Step 6)

---

## 1. Purpose

Step 4 introduced the `BaseTool` / `ToolRegistry` contracts but shipped no
concrete tools. Step 6 provides the nine tools the skills need to read PDFs,
search study material, calculate, search the web, manage flashcards and quizzes,
schedule study plans, read progress, and manage files — **without duplicating
repositories or models**.

Each tool is a thin, validated capability. Business rules that already exist in
`backend/app/repositories/` are reused; the tool adds input validation,
ownership enforcement, safe error handling, and a structured output.

---

## 2. Common architecture

```
ToolRegistry.execute(name, payload)
        │
        ├─ tool = get(name)                    # ToolNotFoundError if absent
        ├─ normalized = tool.validate_input()  # Pydantic schema → AgentValidationError
        ├─ asyncio.wait_for(tool.run(normalized), tool.timeout_seconds)
        │       ├─ success → log tool=<name> status=success duration_ms=…
        │       ├─ timeout → ToolExecutionError (status=timeout)
        │       ├─ AgentValidationError → re-raised (status=invalid_input)
        │       └─ any other exception → ToolExecutionError (status=error)
        └─ return structured result
```

Every tool:

| Requirement | Implementation |
|---|---|
| Inherit the existing interface | `class XTool(BaseTool)` in `app/agent/tools/` |
| Unique name + description | Class attributes `name`, `description` |
| Declared input schema | `input_schema = PydanticModel` |
| Structured output | `dict` (JSON-serialisable) |
| Safe exceptions | Only `AgentValidationError` (client-correctable) or `AgentError`/wrapped `ToolExecutionError` leave the tool |
| Async execution | `async def run(...)`; registry enforces `timeout_seconds` |
| Duplicate prevention | `ToolRegistry.register()` raises `DuplicateRegistrationError` |
| Registration | `build_default_tool_registry()` in `app/agent/tools/__init__.py` |

### Payload convention

Database-backed tools receive the request-scoped session and the authenticated
user id **inside the payload**:

```python
{"user_id": 42, "db": <AsyncSession>, "action": "collect"}
```

`DbToolInput` declares `user_id: int = Field(gt=0)` and
`db: Any` with `arbitrary_types_allowed=True, extra="ignore"`.
Skills inject these values from `SkillContext`; no tool can choose a different
student id because the skill always passes `context.user_id`.

### Error-safety rules

- Internal exception text and secrets never reach the caller.
- `ToolRegistry` converts unexpected exceptions into
  `ToolExecutionError("Tool 'x' failed: ExceptionClass")`.
- Retrieved document and web content is returned as data only. Skills place it
  in a fenced `MemoryItem` block, never in the system prompt, so it is treated
  as untrusted input rather than instructions.

---

## 3. Tool catalogue

| # | Tool | Name | Persists / reads | Main dependencies |
|---|---|---|---|---|
| 1 | `PDFReaderTool` | `pdf_reader` | reads `study_documents` | PyMuPDF, `DocumentRepository` |
| 2 | `DocumentSearchTool` | `document_search` | reads `document_chunks`, `study_documents` | SQLAlchemy, PyMuPDF fallback |
| 3 | `CalculatorTool` | `calculator` | none | Python `ast` (no `eval`) |
| 4 | `WebSearchTool` | `web_search` | none | provider interface, httpx (Tavily) |
| 5 | `FlashcardTool` | `flashcard_tool` | `flashcard_sets`, `flashcards` | `FlashcardRepository` |
| 6 | `QuizGeneratorTool` | `quiz_generator` | `quizzes`, `quiz_questions` | `QuizRepository`, LLM provider |
| 7 | `StudyPlanTool` | `study_plan_tool` | `study_plans`, `study_tasks` | `PlannerRepository` |
| 8 | `ProgressDatabaseTool` | `progress_db` | read-only: `learning_progress`, `quiz_attempts`, `study_tasks`, `flashcard_sets` | repositories |
| 9 | `FileManagerTool` | `file_manager` | `study_documents` + filesystem | `DocumentRepository`, path guard |

### 3.1 PDFReaderTool (`pdf_reader`)

**Purpose:** extract readable text page by page from an uploaded PDF.

**Input**

| Field | Type | Rules |
|---|---|---|
| `user_id` | int | required, `> 0` |
| `db` | AsyncSession | required |
| `document_id` | int \| None | `>= 1`; must belong to `user_id` |
| `file_path` | str \| None | alternative to `document_id`; must resolve inside `uploads/<user_id>/` |
| `max_pages` | int | default 200, 1–1000 |

**Output:** `document_id`, `source_name`, `page_count`, `pages_read`,
`pages[{page, text, char_count}]`, `text`, `word_count`, `char_count`,
`empty_pages`, `truncated`, `scanned_likely`, optional `message`.

**Security controls:** ownership lookup through `DocumentRepository.get_by_id(id, user_id=…)`;
`resolve_user_file()` rejects absolute paths outside the upload base, `..`
traversal, and other students' directories; `.pdf` extension/mime check.

**Limitations:** no OCR (scanned PDFs return `scanned_likely=True` and a clear
message); 200-page default cap; extracted text is untrusted data.

### 3.2 DocumentSearchTool (`document_search`)

**Purpose:** keyword/phrase search across the authenticated student's documents.

**Input:** `user_id`, `db`, `query` (1–200 chars), `limit` (1–20, default 5),
`document_id` (optional filter).

**Output:** `{query, results:[{document_id, document_name, page, chunk_index,
score, snippet}], count, searched_documents, semantic_search:false}`.

**Implementation:** searches stored `DocumentChunk` rows joined to
`StudyDocument`, with **both** `chunk.user_id` and `document.user_id` filtered.
Documents without chunks fall back to extracting `.pdf` pages or `.txt`/`.md`
paragraphs from the user's folder.

**Security controls:** user-scoped document list; a foreign `document_id`
returns an empty result with a neutral message (no data leakage); unsafe stored
paths are skipped and logged without exposing details.

**Limitations:** lexical matching only; `semantic_search` is fixed to `false`
until embeddings are added. The result shape is already future-compatible.

### 3.3 CalculatorTool (`calculator`)

**Purpose:** evaluate arithmetic, percentages, powers, and a small set of math
functions **without executing code**.

**Input:** `expression` (1–500 chars), `precision` (0–12, default 6).

**Output:** `{expression, normalized_expression, result, raw_result,
value_type, precision}`.

**Safety:** parses with `ast.parse(..., mode="eval")` and walks a whitelist:
numeric constants, `pi`/`e`, unary `+/-`, `+ - * / // % **`, and named
functions (`sqrt, abs, round, min, max, log, log10, exp, sin, cos, tan, floor,
ceil`). Calls, attributes, comprehensions, lambdas, comparisons, booleans and
unknown names are rejected. `eval()` is never used.

**Limits:** max 100 AST nodes, depth 20, exponent ≤ 1000; division by zero,
overflow, non-finite and non-real results become `AgentValidationError`.

### 3.4 WebSearchTool (`web_search`)

**Purpose:** retrieve external educational sources through a configurable
provider.

**Input:** `query` (1–300 chars), `max_results` (1–10, default 5).

**Provider interface:** `SearchProvider` (abstract) with `name`, `available`,
`reason`, `search(query, max_results) -> list[SearchResult(title, snippet, url)]`.

**Output (available):** `{available:true, provider, query, results:[{title,
snippet, url}], count, message}`.
**Output (unavailable):** `{available:false, provider, query, results:[],
message:"Web search is not configured…"}`.

**Configuration:** `WEB_SEARCH_PROVIDER` = `none` (default) or `tavily`;
`WEB_SEARCH_API_KEY`; `WEB_SEARCH_MAX_RESULTS`; `WEB_SEARCH_TIMEOUT_SECONDS`.
`build_search_provider()` returns `UnavailableSearchProvider` when the provider
is `none`, unknown, or Tavily is selected without a key.

**Guarantees:** no fabricated results — an unconfigured or failed search yields
an explicit unavailability message or a safe `ToolExecutionError`; provider
error text and API keys are never surfaced.

**Limitations:** only the Tavily adapter is implemented; search results are
untrusted content and are fenced before being shown to an LLM.

### 3.5 FlashcardTool (`flashcard_tool`)

**Purpose:** validated flashcard CRUD and spaced-repetition review.

**Input:** `user_id`, `db`, `action`
(`create | list_sets | list_cards | get | update | delete | review`), `set_id`,
`card_id`, `title`, `front`, `back`, `card_type`, `cards[]`,
`source_document_id`, `source_notes_id`, `remembered`.

**Output:** create → `{set_id, created, card_ids, cards}`; list_sets →
`{total, due_count, sets}`; list_cards → `{set_id, title, cards}`; get/update →
card dict; delete → `{deleted, card_id|set_id}`; review → `{card_id,
remembered, box, interval_days, next_review_date}`.

**Security controls:** every repository call is scoped by `user_id`; foreign
sets/cards raise `AgentValidationError`; front/back must be non-empty; card
count limits come from the schema.

**Limitations:** `card_type` is free text (default `QA`); review intervals use
the fixed Leitner-style table `1/3/7/14/30` days.

### 3.6 QuizGeneratorTool (`quiz_generator`)

**Purpose:** generate, validate, persist, and retrieve practice questions.

**Input:** `user_id`, `db`, `action` (`generate|save|get|list`), `source_text`,
`topic`, `count` (1–20), `difficulty` (`easy|medium|hard`), `question_types[]`,
`title`, `document_id`, `quiz_id`, `questions[]`.

**Output (generate):** `{quiz_id, title, difficulty, question_count,
questions[{question_type, prompt, options, correct_answer, explainer,
topic_tag}], provider, fallback, …prompt telemetry}`.

**AI usage:** a real provider is called through the existing `PromptManager`
with `Intents.TEST_PREPARATION`; the source is supplied as a
`MemoryItem(category="source_document")`. MockProvider requires ≥80 characters
of material and builds deterministic questions, labelled `fallback: true`.

**Validation:** question type aliases are normalised; MCQ answers accept a
zero-based index, a letter, or an option value; true/false accepts
`true/false/yes/no`; short answers need a reference answer. Invalid items are
dropped, and `save` fails if none remain.

**Security controls:** quizzes are always created with the authenticated
`user_id`; `get`/`list` are user-scoped; cross-user ids raise
`AgentValidationError`.

**Limitations:** the LLM path depends on provider quality; unparseable model
output raises a clear error instead of inventing questions.

### 3.7 StudyPlanTool (`study_plan_tool`)

**Purpose:** create day-by-day study plans and tasks inside a daily time
budget, and manage their lifecycle.

**Input:** `user_id`, `db`, `action` (`create|list|get|complete_task`),
`subjects[]`, `exam_date`, `daily_minutes` (30–960), `difficulty` (1–5),
`goal`, `plan_id`, `task_id`.

**Output (create):** `{plans, scheduled{ISO_date:[tasks]}, scheduled_days,
total_tasks, daily_minutes, horizon_days, weeks, goal}`; list → active plans
with completion counts; get → plan + tasks; complete_task → `{task_id, status}`.

**Scheduling:** horizon = days until the exam (capped at 60); plans are ordered
by earliest deadline then highest difficulty; each day allocates
`max(20, min(60, daily_minutes / eligible_plans))` per subject and never
exceeds the remaining daily budget. Re-creating a plan deletes and regenerates
its tasks, preventing duplicates or double-booking.

**Security controls:** plans/tasks are always user-scoped; foreign plan/task
ids raise `AgentValidationError`.

**Limitations:** the scheduler is deterministic; it does not model personal
calendars, so "conflicts" are limited to the daily minute budget.

### 3.8 ProgressDatabaseTool (`progress_db`)

**Purpose:** read the student's real learning records and compute basic
statistics.

**Input:** `user_id`, `db`, `action`
(`collect|quiz_scores|completed_tasks|learning_progress|activity`), `limit`
(1–500, default 200).

**Output:** `collect` → `{data_points, insufficient_data, metrics{average_mastery,
average_quiz_score, best_quiz_score, composite_indicator, tasks_completed,
tasks_total, task_completion_rate, flashcard_sets, flashcard_reviews,
quiz_attempts, topics_tracked}, strong_topics, weak_topics, topics,
flashcard_sets, quiz_attempts}`.

**Guarantees:** read-only; every query filters on the authenticated `user_id`;
missing data yields `null` metrics and `insufficient_data: true` instead of
estimated numbers. `composite_indicator` is re-normalised over the available
components so absent data is not treated as zero.

**Limitations:** mastery values are whatever the existing quiz/flashcard flows
recorded; the tool does not infer mastery.

### 3.9 FileManagerTool (`file_manager`)

**Purpose:** safely list, inspect, validate, and delete study documents.

**Input:** `user_id`, `db`, `action`
(`list|get|delete|exists|validate_path`), `document_id`, `file_path`.

**Output:** list → `{total, documents[{document_id, filename,
file_size_bytes, mime_type, course_tag, topic_tags, file_exists}]}`; get adds
`relative_path`; delete → `{deleted, document_id}`; exists →
`{document_id, exists_in_database, file_exists}`; validate_path →
`{valid, relative_path, exists}`.

**Security controls:** ownership verified through
`DocumentRepository.get_by_id(id, user_id=…)` before any read/delete;
`resolve_user_file()` confines every path to `uploads/<user_id>/` and rejects
`..` traversal and other students' folders; delete removes the file only after
that check, then the DB row; no absolute server path is returned.

**Limitations:** documents uploaded before Step 6 still have no extracted text
until a tool reads them; file deletion is permanent (no trash).

---

## 4. Cross-cutting security summary

| Threat | Control |
|---|---|
| Cross-student data access | Every DB query is filtered by the authenticated `user_id`; foreign ids raise a neutral validation error |
| Path traversal | `resolve_user_file()` resolves the candidate and requires `is_relative_to(upload_base)` **and** `is_relative_to(upload_base/<user_id>)` |
| Arbitrary code execution | Calculator uses an AST whitelist; `eval`/`exec` are never called |
| Fabricated data | Web search reports unavailability; progress reports `insufficient_data`; mock quiz output is labelled |
| Secret leakage | Registry wraps unexpected exceptions into class-only messages; API keys are never logged |
| Prompt injection from retrieved content | Documents/web snippets become `MemoryItem` context inside fenced blocks, not system instructions |
| Runaway execution | Per-tool `timeout_seconds` enforced with `asyncio.wait_for` |
| Duplicate registration | `ToolRegistry.register()` rejects duplicate names |

---

## 5. File map

| File | Content |
|---|---|
| `backend/app/agent/tool_registry.py` | `BaseTool`, `ToolRegistry` (schema validation, timeout, logging) |
| `backend/app/agent/tools/common.py` | `DbToolInput`, DB/user guards, upload path guard |
| `backend/app/agent/tools/pdf_reader.py` | `PDFReaderTool`, `extract_pdf_pages()` |
| `backend/app/agent/tools/document_search.py` | `DocumentSearchTool` |
| `backend/app/agent/tools/calculator.py` | `CalculatorTool` |
| `backend/app/agent/tools/web_search.py` | `WebSearchTool`, provider interface/adapters |
| `backend/app/agent/tools/flashcard_tool.py` | `FlashcardTool` |
| `backend/app/agent/tools/quiz_generator.py` | `QuizGeneratorTool` |
| `backend/app/agent/tools/study_plan_tool.py` | `StudyPlanTool` |
| `backend/app/agent/tools/progress_db.py` | `ProgressDatabaseTool` |
| `backend/app/agent/tools/file_manager.py` | `FileManagerTool` |
| `backend/app/agent/tools/__init__.py` | Exports + `build_default_tool_registry()` |
| `backend/app/agent/text_utils.py` | Shared pure text helpers (avoids tool↔skill import cycles) |
