# 10. Tools and Integrations

## 10.1 Overview

The nine agent tools are thin, validated capabilities under
`backend/app/agent/tools/`. Each inherits `BaseTool`, declares a Pydantic input schema,
returns a JSON-serialisable dictionary and is registered through
`build_default_tool_registry()`. Business rules remain in the existing repositories;
the tool adds validation, ownership enforcement, safe errors and a stable output shape.

`ToolRegistry.execute()` performs four steps: look up the tool, validate the payload,
run it under `asyncio.wait_for` with the tool's timeout, and convert unexpected
exceptions into `ToolExecutionError` containing only the exception class name. A
timeout becomes a tool error, and client-correctable problems raise
`AgentValidationError`.

Database-backed tools receive `user_id` and the request-scoped `AsyncSession` inside the
payload. Skills copy `user_id` from `SkillContext`, so a tool cannot select a different
student id. Retrieved document and web content is treated as untrusted data and is
placed in fenced prompt context, never in system instructions.

## 10.2 Tool Catalogue

| Tool | Purpose | Input summary | Dependencies | User scoping | Failure modes |
|---|---|---|---|---|---|
| `pdf_reader` | Extract PDF text page by page | `document_id` or `file_path`, `max_pages` 1-1000 (default 200) | PyMuPDF, `DocumentRepository`, upload path guard | Ownership lookup or path confined to `uploads/<user_id>/` | PDF missing/corrupt, not a PDF, PyMuPDF absent, scanned PDF (no OCR), page cap |
| `document_search` | Keyword search across owned documents | `query` 1-200, `limit` 1-20, optional `document_id` | SQLAlchemy; PyMuPDF/text fallback | Chunk and document queries both filter `user_id`; foreign id returns an empty neutral result | Empty query, no documents, unsafe stored path skipped, PDF read error |
| `calculator` | Safe arithmetic and percentages | `expression` 1-500, `precision` 0-12 | Python `ast`, `math` | No data access | Syntax error, unsupported construct, division by zero, overflow, non-finite or non-real result |
| `web_search` | External educational search | `query` 1-300, `max_results` 1-10 | `httpx`, Tavily adapter | No student data sent; query only | Provider unavailable, timeout, HTTP failure, invalid provider response |
| `flashcard_tool` | Flashcard and set CRUD plus review | Action, `set_id`, `card_id`, front/back, card type, cards, source ids, `remembered` | `FlashcardRepository` | Every repository call filtered by `user_id` | Empty front/back, foreign set or card, invalid action, missing identifiers |
| `quiz_generator` | Generate, validate, persist and retrieve quizzes | Action, source text/topic, count 1-20, difficulty, types, title, document/quiz ids, questions | `QuizRepository`, LLM provider, `PromptManager` | Quizzes always stored with the authenticated `user_id`; foreign ids rejected | Insufficient material, unparseable model output, no valid questions on save |
| `study_plan_tool` | Create and manage day-by-day plans | Action, subjects, exam date, daily minutes 30-960, difficulty 1-5, goal, plan/task ids | `PlannerRepository` | Plans and tasks always user-scoped | Missing or invalid dates, foreign plan/task, no eligible subjects |
| `progress_db` | Read real learning statistics | Action (`collect`, `quiz_scores`, `completed_tasks`, `learning_progress`, `activity`), `limit` 1-500 | Learning, quiz, task and flashcard repositories | Every query filters the authenticated `user_id` | Missing data returns `null` metrics and `insufficient_data: true`; no writes |
| `file_manager` | List, inspect, validate and delete documents | Action `list`/`get`/`delete`/`exists`/`validate_path`, `document_id`, `file_path` | `DocumentRepository`, upload path guard | Ownership check plus path confined to `uploads/<user_id>/` | Missing ids, foreign document, traversal attempt, file removal `OSError` |

## 10.3 Web Search Availability

`WEB_SEARCH_PROVIDER` defaults to `none`. In that state `build_search_provider()`
returns an `UnavailableSearchProvider`, and the tool returns
`available: false` with an explanatory message and no results. The same happens when
`tavily` is selected without `WEB_SEARCH_API_KEY` or when the provider name is unknown.

When Tavily is configured, the adapter posts to the Tavily API with a bounded timeout
and returns title, snippet and URL for each result. A timeout or HTTP failure raises an
`AgentError`; the internal provider text and API key are never surfaced. The tool never
fabricates search results. The harness therefore reports the web-search scenario as
skipped when no provider is configured, not as passed.

## 10.4 Calculator Safety

The calculator never calls `eval()` or `exec()`. It parses the expression with
`ast.parse(..., mode="eval")` and walks a whitelist:

- numeric constants, `pi` and `e`;
- unary plus and minus;
- `+`, `-`, `*`, `/`, `//`, `%` and `**`;
- named functions `sqrt`, `abs`, `round`, `min`, `max`, `log`, `log10`, `exp`, `sin`,
  `cos`, `tan`, `floor` and `ceil`.

Calls, attribute access, comprehensions, lambdas, comparisons, booleans, keyword
arguments and unknown names are rejected. Input is capped at 100 AST nodes, nesting
depth 20 and exponent magnitude 1000. Division by zero, overflow and non-finite or
non-real results become validation errors rather than crashes. Percent syntax is
normalised before parsing, so "20% of 50" becomes ordinary arithmetic.

## 10.5 File Manager Path Safety

Every file operation passes through `resolve_user_file()`. The stored path is resolved,
then two checks are applied:

1. The resolved path must be inside the global upload directory.
2. The resolved path must be inside `uploads/<user_id>/`.

This rejects absolute paths outside the upload tree, `..` traversal and other students'
folders. Database operations additionally use `DocumentRepository.get_by_id(id,
user_id=...)`. Deletion removes the file only after the ownership and path checks, then
deletes the database row. No absolute server path is returned to the caller; only a
relative path is exposed.

## 10.6 PDF and Text Extraction

`PDFReaderTool` uses PyMuPDF to open a PDF and extract text page by page. It reports the
page count, pages read, per-page text, total text, word and character counts, empty-page
count, whether the read was truncated and whether the document is likely scanned. If no
text is found, `scanned_likely` is true and the response states that OCR is unavailable.
The default page cap is 200.

`DocumentSearchTool` searches stored `document_chunks` when present. If a document has
no chunks, it falls back to extracting up to 50 PDF pages or to splitting `.txt` and
`.md` files into paragraphs at blank lines. The fallback is bounded: text files larger
than 2 MB are skipped. Search is lexical: it counts substring occurrences, ranks by
count, and returns a snippet with document name, page and chunk index. `semantic_search`
is fixed to `false` because embeddings are not implemented.

Upload itself does not populate `document_chunks`; extraction and chunk-like units are
produced on demand. This keeps upload fast but means search quality depends on the
source text and on the lexical matching strategy.

## 10.7 Cross-Cutting Controls

| Threat | Control |
|---|---|
| Cross-student access | Every database query is filtered by the authenticated `user_id` |
| Path traversal | Resolved path must remain inside the upload base and the user directory |
| Arbitrary code execution | Calculator uses an AST whitelist and never evaluates code |
| Fabricated data | Web search reports unavailability; progress reports insufficient data |
| Secret leakage | Registry wraps exceptions into class-only messages; keys are never logged |
| Prompt injection | Retrieved content is data inside fenced context, not instructions |
| Runaway execution | Per-tool timeout enforced by the registry |
| Duplicate registration | `ToolRegistry.register()` rejects duplicate names |
