# 7. Database Design

## 7.1 Overview

StudyX uses SQLite 3 accessed asynchronously through `aiosqlite` and SQLAlchemy 2.0.
The default database file is `backend/data/studyx.db`; the location is configurable
through `DATABASE_URL`. The schema contains sixteen tables and follows a
single-application, multi-user design. Every top-level student-owned table carries a
`user_id` foreign key to `users.id`; `quiz_questions` is owned through its parent quiz.

The schema is created by SQLAlchemy metadata at application startup and extended by
a small idempotent migration step. There is no separate migration framework.

## 7.2 Design Principles

- **Explicit ownership.** Every student-owned table stores `user_id`; queries in the
  repository layer are filtered by the authenticated user rather than by client input.
- **Referential integrity.** Child rows use `ON DELETE CASCADE`; optional source links
  (`notes.source_document_id`, `flashcard_sets.source_document_id`,
  `flashcard_sets.source_notes_id`) use `ON DELETE SET NULL`.
- **Append-only audit data.** Execution logs are never updated; they are the primary
  debugging artefact for agent behaviour.
- **Denormalised tags.** Topic tags are comma-separated text on documents and notes;
  this avoids a join table for a small single-student corpus.
- **JSON stored as text.** Quiz options, source ids and answers are serialised JSON text.
- **No soft deletes.** Deleting a document removes both its file and its rows.

## 7.3 The Sixteen Tables

| Table | Purpose | Key columns | Main relationships |
|---|---|---|---|
| `users` | Account identity and credentials | `id`, `email` (unique), `hashed_password`, `display_name`, `is_active` | Parent of all student-owned tables |
| `user_profiles` | Study preferences and consent | `user_id` (unique), `daily_study_hours`, `academic_level`, `personalization_enabled` | 1:1 with `users` |
| `study_documents` | Uploaded study material metadata | `user_id`, `filename`, `stored_path`, `file_size_bytes`, `mime_type`, `course_tag`, `topic_tags`, `word_count` | N:1 `users`; 1:N `document_chunks`, `notes`, `flashcard_sets` |
| `document_chunks` | Extracted text units for search | `document_id`, `user_id`, `chunk_index`, `content` | N:1 `study_documents`, `users` |
| `homework_sessions` | Homework conversation records | `user_id`, `subject`, `problem_text`, `conversation_id` (unique), `status` | N:1 `users` |
| `notes` | Generated or edited study notes | `user_id`, `source_document_id`, `title`, `style`, `content`, `key_terms`, `topic_tags`, `is_edited` | N:1 `users`; optional N:1 `study_documents` |
| `flashcard_sets` | Grouping of flashcards | `user_id`, `source_document_id`, `source_notes_id`, `title` | N:1 `users`; optional source links; 1:N `flashcards` |
| `flashcards` | Individual review cards | `user_id`, `flashcard_set_id`, `card_type`, `front_text`, `back_text`, `box`, `last_reviewed`, `next_review_date` | N:1 `flashcard_sets`, `users` |
| `quizzes` | Generated quiz metadata | `user_id`, `title`, `difficulty`, `question_count`, `source_document_ids` | N:1 `users`; 1:N `quiz_questions`, `quiz_attempts` |
| `quiz_questions` | Questions belonging to one quiz | `quiz_id`, `question_index`, `question_type`, `prompt`, `options`, `correct_answer`, `explainer`, `topic_tag` | N:1 `quizzes` |
| `quiz_attempts` | Submitted answers and scores | `user_id`, `quiz_id`, `score_percentage`, `answers_json`, `duration_seconds` | N:1 `users`, `quizzes` |
| `study_plans` | Exam-oriented study plan | `user_id`, `exam_date`, `course_name`, `difficulty`, `rationale`, `is_active` | N:1 `users`; 1:N `study_tasks` |
| `study_tasks` | Daily plan tasks | `user_id`, `study_plan_id`, `task_date`, `task_type`, `target_id`, `title`, `duration_minutes`, `status`, `completed_at` | N:1 `study_plans`, `users` |
| `learning_progress` | Per-topic mastery record | `user_id`, `topic`, `mastery_score`, `total_quizzes_taken`, `total_flashcard_reviews`, `last_signal_at` | N:1 `users`; unique `(user_id, topic)` |
| `agent_memories` | Student-scoped personalization memory | `user_id`, `memory_type`, `subject`, `source`, `content`, `topic_tags`, `importance`, `enabled`, `last_used_at` | N:1 `users` |
| `agent_execution_logs` | Append-only agent audit trail | `user_id`, `intent`, `skill_name`, `llm_provider`, `status`, `duration_ms`, `error_message` | N:1 `users` |

## 7.4 Ownership and User Isolation

The authenticated user id is taken from the JWT and supplied to services and
repositories. Client request bodies never contain `user_id`. Repositories expose
owner-scoped reads; services compare the row owner with the current user and return
`403` or `404` when the row belongs to another student. The agent tools follow the
same rule: a database-backed tool receives `user_id` from `SkillContext`, and every
query filters on it.

`document_chunks` redundantly stores `user_id` in addition to `document_id`, so search
queries filter both the chunk and its parent document instead of relying on the join alone.

## 7.5 Spaced-Repetition Fields

The `flashcards` table implements a Leitner-style schedule:

- `box` is an integer stage from 1 to 5.
- `last_reviewed` records the most recent review time.
- `next_review_date` is a required date used by the "due today" query.
- Review intervals are fixed at 1, 3, 7, 14 and 30 days.
- The index `(user_id, next_review_date)` supports due-card retrieval.

## 7.6 Memory Table

`agent_memories` is the single memory store. Step 9 extended the original table
instead of creating a parallel one. The extension added `memory_type`, `subject`,
`source`, `enabled`, `last_used_at` and `updated_at`. The legacy `category` column is
still written so older code paths remain compatible.

Supported memory types are `profile`, `learning_preference`, `academic_context`,
`progress` and `interaction`. The table has a 200-row per-user cap enforced by the
service layer, and disabled rows are never retrieved. Indexes are:

- `ix_agent_memories_user_id`
- `ix_agent_memories_user_type` on `(user_id, memory_type, enabled)`
- `ix_agent_memories_user_updated` on `(user_id, updated_at)`

## 7.7 Execution Log Table

`agent_execution_logs` records one row per agent request. It stores the classified
intent, selected skill, prompt version, prompt text (truncated before storage), LLM
provider and model, raw output, final response JSON, status, error message and
duration. The table is append-only and is indexed by `(user_id, created_at)` for
recent-history queries. Logging failures are swallowed so that an audit write cannot
break a student response.

## 7.8 Indexes and Constraints

| Table | Index or constraint | Rationale |
|---|---|---|
| `users` | unique `email` | Prevent duplicate accounts |
| `user_profiles` | unique `user_id` | Enforce one profile per account |
| `study_documents` | `(user_id, course_tag)` | Course-filtered document lists |
| `document_chunks` | `(document_id, chunk_index)` | Ordered chunk retrieval |
| `flashcards` | `(user_id, next_review_date)` | Due-card queries |
| `study_tasks` | `(user_id, task_date)` | Today/week planner views |
| `learning_progress` | unique `(user_id, topic)`, check `mastery_score BETWEEN 0 AND 100` | One row per topic and valid scores |
| `study_plans` | check `difficulty BETWEEN 1 AND 5` | Valid plan difficulty |
| `agent_memories` | `(user_id, memory_type, enabled)`, `(user_id, updated_at)` | Typed and recent memory retrieval |
| `agent_execution_logs` | `(user_id, created_at)` | Recent execution history |

## 7.9 Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--|| user_profiles : has
    users ||--o{ study_documents : owns
    users ||--o{ homework_sessions : tracks
    users ||--o{ notes : creates
    users ||--o{ flashcard_sets : owns
    users ||--o{ flashcards : studies
    users ||--o{ quizzes : generates
    users ||--o{ quiz_attempts : takes
    users ||--o{ study_plans : plans
    users ||--o{ study_tasks : executes
    users ||--o{ learning_progress : records
    users ||--o{ agent_memories : stores
    users ||--o{ agent_execution_logs : logs
    study_documents ||--o{ document_chunks : contains
    study_documents ||--o{ notes : source
    study_documents ||--o{ flashcard_sets : source
    notes ||--o{ flashcard_sets : source
    flashcard_sets ||--o{ flashcards : contains
    quizzes ||--o{ quiz_questions : contains
    quizzes ||--o{ quiz_attempts : receives
    study_plans ||--o{ study_tasks : contains
```

The diagram is intentionally condensed: every student-owned entity points to
`users`, and only the domain-relevant secondary relationships are shown.

## 7.10 SQLite and Idempotent Migration

SQLite was selected for a single-instance academic deployment: it requires no server
process and keeps the project easy to demonstrate. Limited write concurrency is an
accepted trade-off for the expected workload.

Startup performs two steps:

1. `Base.metadata.create_all()` creates any missing tables.
2. `app/database/migrations.py` inspects existing tables and adds only missing columns,
   then creates indexes with `IF NOT EXISTS`.

The migration is idempotent and never drops or rewrites existing rows. It was verified
against a Step 8 database: the memory columns and indexes were added while existing rows
remained readable.

## 7.11 Verified Integrity

The final snapshot contains sixteen tables, `PRAGMA foreign_key_check` reported no
violations, orphan checks returned zero, and the isolated end-to-end database contained
eighteen test users with eighteen matching profiles.
