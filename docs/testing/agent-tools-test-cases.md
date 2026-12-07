# Agent Tools Test Cases (Step 6)

**Project:** StudyX – AI-Powered Study Partner
**Test module:** `backend/tests/test_tools.py`
**Framework:** pytest 8.3.3, pytest-asyncio 0.24 (`asyncio_mode = auto`)
**Database:** in-memory SQLite per test (`sqlite+aiosqlite:///:memory:`)
**External services:** none — PyMuPDF generates local PDFs; web search uses
local provider doubles

---

## 1. Coverage summary

| Area | Test functions | Cases (with parameterisation) |
|---|---|---|
| Registration and duplicate prevention | 4 | 4 |
| CalculatorTool | 5 | 13 |
| WebSearchTool | 5 | 5 |
| PDFReaderTool | 5 | 5 |
| DocumentSearchTool | 4 | 4 |
| FlashcardTool | 3 | 3 |
| QuizGeneratorTool | 5 | 5 |
| StudyPlanTool | 3 | 3 |
| ProgressDatabaseTool | 3 | 3 |
| FileManagerTool | 3 | 3 |
| Registry execution safety | 2 | 2 |
| Skill-to-tool integration | 9 | 9 |
| **Total** | **51** | **59** |

`test_tools.py` defines 51 test functions; 8 extra cases come from
parametrisation (`test_calculator_evaluates_safely` ×5,
`test_calculator_blocks_code_execution` ×5), giving 59 collected tests.

---

## 2. Registration and architecture

| ID | Test | Purpose |
|---|---|---|
| T-REG-01 | `test_default_registry_registers_nine_tools` | Exactly nine tools with the required names |
| T-REG-02 | `test_every_tool_implements_base_tool_contract` | Every tool subclasses `BaseTool`, has name/description/schema and an async `run` |
| T-REG-03 | `test_duplicate_tool_registration_is_rejected` | `DuplicateRegistrationError` on a repeated name |
| T-REG-04 | `test_unknown_tool_lookup_raises` | Unknown lookup raises an agent error |

## 3. CalculatorTool

| ID | Test | Purpose |
|---|---|---|
| T-CALC-01 | `test_calculator_evaluates_safely` (5 cases) | `(2+3)*4`, `15% of 200`, `2^10`, `sqrt(81)+1`, `50%` |
| T-CALC-02 | `test_calculator_rejects_division_by_zero` | Clear validation error |
| T-CALC-03 | `test_calculator_blocks_code_execution` (5 cases) | `__import__`, `open()`, unknown names, `lambda`, conditional expressions rejected |
| T-CALC-04 | `test_calculator_schema_validation` | Empty/missing expression and out-of-range precision |
| T-CALC-05 | `test_calculator_input_schema_is_strict` | Default precision applied by the schema |

## 4. WebSearchTool

| ID | Test | Purpose |
|---|---|---|
| T-WEB-01 | `test_web_search_reports_unavailable_without_fabricating` | `available=false`, empty results, clear message |
| T-WEB-02 | `test_web_search_returns_provider_results_with_sources` | Titles/snippets/URLs from an injected provider |
| T-WEB-03 | `test_web_search_provider_error_is_wrapped_without_leaking_details` | `ToolExecutionError` without provider internals |
| T-WEB-04 | `test_web_search_rejects_blank_query` | Whitespace-only query rejected |
| T-WEB-05 | `test_search_provider_configuration_requires_a_key` | `none`, missing Tavily key, configured Tavily, unknown provider |

## 5. PDFReaderTool

| ID | Test | Purpose |
|---|---|---|
| T-PDF-01 | `test_pdf_reader_extracts_pages_with_page_numbers` | Real 2-page PDF, page numbers preserved |
| T-PDF-02 | `test_pdf_reader_handles_blank_scanned_pdf` | Empty page → `scanned_likely`, explanatory message |
| T-PDF-03 | `test_pdf_reader_enforces_document_ownership` | Another student's document rejected |
| T-PDF-04 | `test_pdf_reader_rejects_non_pdf_and_traversal` | `../../../etc/passwd` and a missing document rejected |
| T-PDF-05 | `test_pdf_reader_rejects_txt_document` | Only `.pdf` documents can be read |

## 6. DocumentSearchTool

| ID | Test | Purpose |
|---|---|---|
| T-DOC-01 | `test_document_search_finds_owned_chunks` | Snippet, document name, chunk index returned |
| T-DOC-02 | `test_document_search_isolates_students` | Other student sees zero results, including a direct foreign `document_id` |
| T-DOC-03 | `test_document_search_falls_back_to_text_file` | `.txt` document without chunks is extracted from disk |
| T-DOC-04 | `test_document_search_with_no_documents` | Empty account returns a neutral message |

## 7. FlashcardTool

| ID | Test | Purpose |
|---|---|---|
| T-FC-01 | `test_flashcard_tool_crud_lifecycle` | Bulk create, list sets/cards, update, review, delete card/set |
| T-FC-02 | `test_flashcard_tool_is_user_scoped` | Foreign get/delete rejected |
| T-FC-03 | `test_flashcard_tool_validates_question_and_answer` | Empty front rejected |

## 8. QuizGeneratorTool

| ID | Test | Purpose |
|---|---|---|
| T-QUIZ-01 | `test_quiz_generator_mock_builds_and_persists_questions` | Deterministic generation saved to `quizzes`/`quiz_questions` |
| T-QUIZ-02 | `test_quiz_generator_mock_refuses_topic_only` | Mock mode refuses to invent from a topic alone |
| T-QUIZ-03 | `test_quiz_generator_uses_llm_questions` | Scripted provider output normalised into MCQ/TF/short answer |
| T-QUIZ-04 | `test_quiz_generator_save_get_list_and_validation` | Manual save, retrieval, listing, empty-questions rejection |
| T-QUIZ-05 | `test_quiz_generator_is_user_scoped` | Foreign quiz retrieval rejected |

## 9. StudyPlanTool

| ID | Test | Purpose |
|---|---|---|
| T-PLAN-01 | `test_study_plan_respects_daily_budget_and_is_idempotent` | Per-day minutes ≤ budget; re-create does not duplicate tasks |
| T-PLAN-02 | `test_study_plan_list_get_and_complete` | List, get with tasks, mark complete |
| T-PLAN-03 | `test_study_plan_requires_exam_date_and_isolates_users` | Missing deadline rejected; foreign plan/task rejected |

## 10. ProgressDatabaseTool

| ID | Test | Purpose |
|---|---|---|
| T-PROG-01 | `test_progress_tool_computes_real_statistics` | Average mastery/quiz, completion rate, composite, strong/weak topics |
| T-PROG-02 | `test_progress_tool_empty_account_reports_insufficient_data` | Zero data, null metrics, no fabrication |
| T-PROG-03 | `test_progress_tool_is_isolated_and_supports_actions` | `quiz_scores`, `completed_tasks`, `learning_progress` scoped by user |

## 11. FileManagerTool

| ID | Test | Purpose |
|---|---|---|
| T-FILE-01 | `test_file_manager_lists_and_inspects_metadata` | List, metadata, relative path, exists, validate_path |
| T-FILE-02 | `test_file_manager_blocks_traversal_and_other_students` | `../<other>/secret.txt` and `../../outside.txt` rejected |
| T-FILE-03 | `test_file_manager_deletes_owned_document_only` | Foreign delete rejected; owner delete removes file and row |

## 12. Registry execution safety

| ID | Test | Purpose |
|---|---|---|
| T-SAFE-01 | `test_registry_enforces_timeout` | Slow tool → `ToolExecutionError` after `timeout_seconds` |
| T-SAFE-02 | `test_registry_wraps_unexpected_tool_errors` | Unexpected exception text is not leaked |

## 13. Skill-to-tool integration

| ID | Test | Expected `tools_used` |
|---|---|---|
| T-INT-01 | `test_homework_skill_invokes_calculator_only_when_needed` | `["calculator"]` |
| T-INT-02 | `test_homework_skill_does_not_call_tools_for_plain_question` | `[]` |
| T-INT-03 | `test_homework_skill_uses_document_search_when_requested` | `["document_search"]` |
| T-INT-04 | `test_homework_skill_web_search_unavailable_is_reported` | no `web_search`, warning present |
| T-INT-05 | `test_notes_skill_uses_pdf_reader_for_unparsed_document` | `["pdf_reader"]` |
| T-INT-06 | `test_flashcard_skill_uses_flashcard_tool` | `["flashcard_tool"]` |
| T-INT-07 | `test_test_prep_skill_uses_quiz_generator` | `["quiz_generator"]` |
| T-INT-08 | `test_study_planner_skill_uses_study_plan_tool` | `["study_plan_tool"]` |
| T-INT-09 | `test_progress_skill_uses_progress_database_tool` | `["progress_db"]` |

*(T-INT-01…09 are nine test functions covering the conditional-invocation rule
and each skill's tool wiring.)*

---

## 14. How to run

```bash
cd backend
python -m pytest tests/test_tools.py -q      # Step 6 tools only
python -m pytest tests/ -q                   # full regression suite
```
