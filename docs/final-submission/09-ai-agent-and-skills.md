# 9. AI Agent and Skills

## 9.1 Overview

All AI-assisted requests enter through `POST /api/v1/agent/chat`, which requires a
bearer token and calls `AgentOrchestrator.handle()`. The orchestrator is the only
component that classifies intent, selects a skill, retrieves memory, validates output
and writes an execution log.

Seven skills are registered: the six study skills required by the product and
`GeneralQuestionSkill`, which remains the safe fallback for tutoring, document and
general questions. Intent classification is deterministic and rule-based; it is not an
LLM.

## 9.2 Orchestrator Integration

The request pipeline is:

1. Validate and normalise the message.
2. Classify the intent with `RuleBasedIntentClassifier`.
3. Recall only relevant, user-scoped memories; a failure degrades to no memory.
4. Select the first registered skill that supports the intent.
5. Build a `SkillContext` with user id, message, intent, memory, tool registry, prompt
   manager, provider, options and database session.
6. Execute the skill; the skill calls tools only when needed.
7. Validate the `SkillResult` with `ResponseValidator`.
8. Return the response without persisting conversation turns.
9. Write one `agent_execution_logs` row; a logging failure never breaks the response.

`SkillContext` is the only channel through which a skill receives student context.
Skills never query `agent_memories` directly and never receive a user id from the
request body. `SkillResult` carries the text, tools used, source references, metadata,
a `requires_sources` flag and warnings. `PromptManager` places memory and retrieved
documents inside a fenced, data-labelled context block rather than in system
instructions.

## 9.3 Intent-to-Skill Mapping

| Intent | Selected skill | Behaviour |
|---|---|---|
| `homework_help` | `homework_helper` | Step-by-step coaching; optional hint-only mode |
| `generate_notes` | `ai_notes` | Structured notes from supplied material |
| `generate_flashcards` | `flashcards` | Generate, list or review cards |
| `test_preparation` | `test_prep` | Generate a quiz or submit answers |
| `tutor_question` | `general_question` | Fallback tutoring through the provider |
| `create_study_plan` | `study_planner` | Day-by-day plan within a budget |
| `analyze_progress` | `progress_analysis` | Read-only analysis of student records |
| `document_question` | `general_question` | Fallback answer grounded in supplied context |
| `general_question` | `general_question` | Fallback for conversation and unmatched input |

The six study intents have exactly one owning skill. `tutor_question`,
`document_question` and `general_question` share `GeneralQuestionSkill`. When no rule
matches, the classifier returns `general_question` with low confidence.

## 9.4 Skill Details

| Skill | Purpose | Inputs | Tools | Persistence | Error behaviour |
|---|---|---|---|---|---|
| `HomeworkHelperSkill` (`homework_helper`) | Coach a homework problem with labelled reasoning | Problem text; optional `hint_only` | `calculator`, `document_search`, `web_search` | `homework_sessions` (best effort) | Provider errors propagate; write failure is a warning; mock returns a checklist and no solution |
| `AINotesSkill` (`ai_notes`) | Structured notes from supplied material | `source_text`, `document_id` or message text; title, style, topic; at least 60 chars | `pdf_reader`, `document_search` | `notes` | Missing material raises `SkillUnavailableError`; write failure rolls back; foreign documents rejected |
| `FlashcardSkill` (`flashcards`) | Generate, list and review card sets | Material, `count` 1-20, difficulty, action `generate`/`list`/`review` | `pdf_reader`, `flashcard_tool` | `flashcard_sets`, `flashcards` | Unparseable output is a hard error; foreign sets rejected; mock fallback labelled |
| `TestPrepSkill` (`test_prep`) | Generate quizzes and grade answers | Material/topic, count, difficulty, question types, or submit with `quiz_id` and answers | `pdf_reader`, `quiz_generator` | `quizzes`, `quiz_questions`, `quiz_attempts`, `learning_progress` | Short answers use 40% keyword overlap; foreign quizzes rejected; mock needs 80 chars |
| `StudyPlannerSkill` (`study_planner`) | Day-by-day plan within a daily budget | Subjects, goal, deadline, daily hours, difficulty, action | `study_plan_tool` | `study_plans`, `study_tasks` | Horizon capped at 60 days; daily budget enforced; defaults reported as warnings |
| `ProgressAnalysisSkill` (`progress_analysis`) | Report mastery and activity from real records | Natural-language request only | `progress_db` | Read-only | Missing data yields an explicit insufficient-data report with `null` metrics |

Skill-specific notes:

- `HomeworkHelperSkill` detects hint-only wording, labels facts and assumptions, and
  never claims a solution was verified when no real model was used.
- `AINotesSkill` and `FlashcardSkill` extract text through tools only for documents
  owned by the authenticated student.
- `TestPrepSkill` updates mastery by +10 for a correct answer and -5 for an incorrect
  answer; MCQ accepts an index, letter or option text, and true/false accepts common
  variants.
- `StudyPlannerSkill` replaces existing tasks when a plan is regenerated, preventing
  duplicates and double-booking.
- `ProgressAnalysisSkill` computes every figure locally; a real provider can add a
  coaching note but cannot change the numbers.

## 9.5 GeneralQuestionSkill Fallback

`GeneralQuestionSkill` supports `general_question`, `tutor_question` and
`document_question`. It builds a prompt through `PromptManager`, sends it to the
configured provider, and returns the response with memory source references. It calls
no tools and persists no domain row. With `MockProvider` every response carries a
warning that no real model was called. Document-grounded answers rely on context placed
in the prompt by the caller; the skill does not retrieve files itself.

## 9.6 Error and Persistence Semantics

| Situation | Behaviour |
|---|---|
| Empty or oversized message | Validation error before skill selection |
| No registered skill for an intent | Structured `unsupported_intent` response |
| Missing material in mock mode | `SkillUnavailableError` with actionable guidance |
| Provider timeout or network failure | Provider error logged with status `error` |
| Domain persistence failure | Rollback and error; no partial success claimed |
| Homework session write failure | Non-fatal warning; answer still returned |
| Memory retrieval failure | No memories for that request; answer still returned |
| Response validation failure | Response discarded and logged as invalid |

## 9.7 MockProvider Limitations

`MockProvider` is the default and is deterministic. It performs no semantic reasoning
and makes no network calls. It can quote source sentences, extract terms, apply fixed
schedules and grade objective answers, but it cannot write a genuine worked solution or
produce notes, flashcards or quizzes from a topic alone. Those cases fail honestly with
guidance instead of fabricated academic content.

Every mock response is labelled in three places: a visible fallback banner, a
`SkillResult.warnings` entry, and `metadata.fallback = true`. The provider name is
returned in the API response and recorded in the execution log. The harness reports
`provider mode: mock`; structural checks therefore demonstrate contracts and security,
not factual answer quality.
