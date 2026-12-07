# Database Design

## 1. Overview

- **Database:** SQLite 3 via aiosqlite (async), accessed through SQLAlchemy 2.0.
- **Location:** `backend/data/studyx.db` (configurable via `DATABASE_URL`).
- **Schema strategy:** Single-user (one user row) + foreign-key-resident-all-children pattern. Every child table carries the user's `id` as a foreign key. No multi-tenant isolation is needed — all data belongs to one student.
- **Migrations:** Optional. For simplicity, we may start with `Base.metadata.create_all()` at startup and add Alembic later if schema changes require it.
- **Soft deletes:** Not used for Step 1. Deleting a document physically removes the file + rows — acceptable for a demo.

### Key design notes

1. **Topic tags** are stored on both `study_documents` and `notes` as simple comma-separated strings. This is denormalized but avoids a join table for a single-user corpus of a few hundred entries.
2. **Flashcards** store `front_text` / `back_text` generically; a `card_type` column distinguishes Q/A vs cloze.
3. **Agent execution logs** are append-only; never updated. They are the primary debugging artifact.
4. **Quiz questions** are owned by the quiz, not the bank — no shared question pool for Step 1.
5. **Learning progress** has one row per (user, topic) pair; updated in-place as signals arrive.

---

## 2. All 16 Tables

### 2.1 users

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | Single row for this demo |
| display_name | VARCHAR(100) | | | NOT NULL DEFAULT 'Student' | Shown in header |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

### 2.2 user_profiles

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, UNIQUE, ON DELETE CASCADE | 1:1 with users |
| daily_study_hours | INTEGER | | | NOT NULL DEFAULT 3 | Configurable limit |
| academic_level | VARCHAR(30) | | | DEFAULT 'undergraduate' | Influences tutor explanation depth |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |
| updated_at | TIMESTAMP | | | ON UPDATE CURRENT_TIMESTAMP | |

### 2.3 study_documents

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| filename | VARCHAR(255) | | | NOT NULL | Original upload name |
| stored_path | VARCHAR(500) | | | NOT NULL | Absolute or relative path on disk |
| file_size_bytes | INTEGER | | | NOT NULL | |
| mime_type | VARCHAR(50) | | | NOT NULL | `application/pdf`, `text/plain`, `text/markdown` |
| course_tag | VARCHAR(100) | | | NOT NULL | Student-defined course |
| topic_tags | TEXT | | | DEFAULT '' | Comma-separated, AI-generated |
| word_count | INTEGER | | | DEFAULT 0 | |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

**Index:** `(user_id, course_tag)` for dashboard filtering.

### 2.4 document_chunks

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| document_id | INTEGER | | ✅ study_documents.id | NOT NULL, ON DELETE CASCADE | |
| user_id | INTEGER | | ✅ users.id | NOT NULL | Redundant with join; speeds up filtering |
| chunk_index | INTEGER | | | NOT NULL | 0-based ordering |
| content | TEXT | | | NOT NULL | Raw text of this chunk |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

**Index:** `(document_id, chunk_index)` for ordered retrieval.

### 2.5 homework_sessions

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| subject | VARCHAR(100) | | | | Optional course tag |
| problem_text | TEXT | | | NOT NULL | Student's original problem |
| conversation_id | VARCHAR(64) | | | NOT NULL UNIQUE | UUID; groups follow-up turns |
| status | VARCHAR(20) | | | NOT NULL DEFAULT 'in_progress' | in_progress / completed / abandoned |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |
| updated_at | TIMESTAMP | | | ON UPDATE CURRENT_TIMESTAMP | |

### 2.6 notes

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| source_document_id | INTEGER | | ✅ study_documents.id | ON DELETE SET NULL | Nullable for manual notes |
| title | VARCHAR(255) | | | NOT NULL | |
| style | VARCHAR(30) | | | NOT NULL | concise / detailed / exam_focused |
| content | TEXT | | | NOT NULL | Markdown-formatted notes |
| key_terms | TEXT | | | DEFAULT '' | Comma-separated |
| topic_tags | TEXT | | | DEFAULT '' | |
| is_edited | BOOLEAN | | | NOT NULL DEFAULT FALSE | Student made inline edits |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |
| updated_at | TIMESTAMP | | | ON UPDATE CURRENT_TIMESTAMP | |

### 2.7 flashcard_sets

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| source_document_id | INTEGER | | ✅ study_documents.id | ON DELETE SET NULL | |
| source_notes_id | INTEGER | | ✅ notes.id | ON DELETE SET NULL | |
| title | VARCHAR(255) | | | NOT NULL | |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

### 2.8 flashcards

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| flashcard_set_id | INTEGER | | ✅ flashcard_sets.id | NOT NULL, ON DELETE CASCADE | |
| card_type | VARCHAR(10) | | | NOT NULL | QA / cloze |
| front_text | TEXT | | | NOT NULL | Question or cloze with `{{term}}` |
| back_text | TEXT | | | NOT NULL | Answer or definition |
| box | INTEGER | | | NOT NULL DEFAULT 1 | SRS stage 1..5 |
| last_reviewed | TIMESTAMP | | | NULLABLE | |
| next_review_date | DATE | | | NOT NULL | Calculated by srs_calculator |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

**Index:** `(user_id, next_review_date)` for "due today" queries.

### 2.9 quizzes

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| title | VARCHAR(255) | | | NOT NULL | |
| difficulty | VARCHAR(10) | | | NOT NULL DEFAULT 'medium' | easy / medium / hard |
| question_count | INTEGER | | | NOT NULL | |
| source_document_ids | TEXT | | | DEFAULT '[]' | JSON array stored as text |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

### 2.10 quiz_questions

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| quiz_id | INTEGER | | ✅ quizzes.id | NOT NULL, ON DELETE CASCADE | |
| question_index | INTEGER | | | NOT NULL | Order within quiz |
| question_type | VARCHAR(20) | | | NOT NULL | multiple_choice / true_false / short_answer |
| prompt | TEXT | | | NOT NULL | The question text |
| options | TEXT | | | NULLABLE | JSON array of option labels |
| correct_answer | TEXT | | | NOT NULL | Index (MCQ/TF) or expected text |
| explainer | TEXT | | | NOT NULL | Why this is correct; distractors explained |
| topic_tag | VARCHAR(100) | | | | Which topic this question covers |

### 2.11 quiz_attempts

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| quiz_id | INTEGER | | ✅ quizzes.id | NOT NULL, ON DELETE CASCADE | |
| score_percentage | FLOAT | | | NOT NULL | 0.0 – 100.0 |
| answers_json | TEXT | | | NOT NULL | student's submitted answers, JSON |
| duration_seconds | INTEGER | | | | |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

### 2.12 study_plans

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| exam_date | DATE | | | NOT NULL | |
| course_name | VARCHAR(100) | | | NOT NULL | |
| difficulty | INTEGER | | | NOT NULL CHECK (difficulty BETWEEN 1 AND 5) | |
| rationale | TEXT | | | NULLABLE | AI-generated paragraph |
| is_active | BOOLEAN | | | NOT NULL DEFAULT TRUE | |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |
| updated_at | TIMESTAMP | | | ON UPDATE CURRENT_TIMESTAMP | |

### 2.13 study_tasks

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| study_plan_id | INTEGER | | ✅ study_plans.id | NOT NULL, ON DELETE CASCADE | |
| task_date | DATE | | | NOT NULL | |
| task_type | VARCHAR(30) | | | NOT NULL | read_document / do_flashcards / take_quiz / review_notes |
| target_id | INTEGER | | | NULLABLE | FK to document/flashcard_set/quiz, nullable |
| title | VARCHAR(255) | | | NOT NULL | Human-readable |
| duration_minutes | INTEGER | | | NOT NULL DEFAULT 30 | |
| status | VARCHAR(20) | | | NOT NULL DEFAULT 'pending' | pending / completed / skipped |
| completed_at | TIMESTAMP | | | NULLABLE | |

**Index:** `(user_id, task_date)` for "today's tasks".

### 2.14 learning_progress

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| topic | VARCHAR(100) | | | NOT NULL | Topic name |
| mastery_score | FLOAT | | | NOT NULL DEFAULT 0.0, CHECK (BETWEEN 0 AND 100) | 0–100 |
| total_quizzes_taken | INTEGER | | | NOT NULL DEFAULT 0 | |
| total_flashcard_reviews | INTEGER | | | NOT NULL DEFAULT 0 | |
| last_signal_at | TIMESTAMP | | | NULLABLE | Last time a new signal arrived |
| updated_at | TIMESTAMP | | | ON UPDATE CURRENT_TIMESTAMP | |

**Unique constraint:** `(user_id, topic)` — one row per topic.

### 2.15 agent_memories

Generic free-form storage for the Memory Manager's `semantic_retriever` and conversation context.

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| category | VARCHAR(30) | | | NOT NULL | tutor_turn / homework_turn / insight |
| source_type | VARCHAR(30) | | | | document / notes / flashcard / quiz / tutor / homework |
| source_id | INTEGER | | | NULLABLE | FK hint to the owning row |
| content | TEXT | | | NOT NULL | Raw text |
| topic_tags | TEXT | | | DEFAULT '' | |
| importance | FLOAT | | | DEFAULT 1.0 | Weight for retrieval |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

### 2.16 agent_execution_logs

Append-only audit trail for every agent call.

| Column | Type | PK | FK | Constraints | Notes |
|--------|------|----|----|-------------|-------|
| id | INTEGER | ✅ | | PRIMARY KEY AUTOINCREMENT | |
| user_id | INTEGER | | ✅ users.id | NOT NULL, ON DELETE CASCADE | |
| intent | VARCHAR(50) | | | NOT NULL | classified intent |
| skill_name | VARCHAR(50) | | | NULLABLE | selected skill (null if failed before selection) |
| prompt_version | VARCHAR(20) | | | NULLABLE | e.g., "1.2" |
| prompt_sent | TEXT | | | NULLABLE | Full prompt sent to LLM (truncated if > 4000 chars) |
| llm_provider | VARCHAR(30) | | | NOT NULL | mock / openai_compatible / ... |
| llm_model | VARCHAR(50) | | | NULLABLE | |
| raw_llm_output | TEXT | | | NULLABLE | Raw text from provider |
| final_response_json | TEXT | | | NULLABLE | AgentResponse serialized |
| status | VARCHAR(20) | | | NOT NULL | success / error / fallback |
| error_message | TEXT | | | NULLABLE | |
| duration_ms | INTEGER | | | NOT NULL | Wall-clock |
| created_at | TIMESTAMP | | | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

---

## 3. Relationships Summary

```
users 1──1 user_profiles
users 1──N study_documents
users 1──N homework_sessions
users 1──N notes
users 1──N flashcard_sets
users 1──N flashcards
users 1──N quizzes
users 1──N quiz_attempts
users 1──N study_plans
users 1──N study_tasks
users 1──N learning_progress
users 1──N agent_memories
users 1──N agent_execution_logs

study_documents 1──N document_chunks
study_documents 1──N notes  (via source_document_id, nullable)
study_documents 1──N flashcard_sets  (nullable)

notes 1──N flashcard_sets  (via source_notes_id, nullable)
flashcard_sets 1──N flashcards

quizzes 1──N quiz_questions
quizzes 1──N quiz_attempts

study_plans 1──N study_tasks
```

---

## 4. Indexes Worth Creating Explicitly

SQLite + SQLAlchemy auto-creates indexes for PK/FK. These are additional:

| Table | Index | Rationale |
|-------|-------|-----------|
| `study_documents` | `(user_id, course_tag)` | Dashboard course filtering |
| `document_chunks` | `(document_id, chunk_index)` | Ordered chunk retrieval |
| `flashcards` | `(user_id, next_review_date)` | Due-flashcards query on study planner |
| `learning_progress` | `(user_id, topic)` UNIQUE | Prevent duplicate topic rows |
| `agent_execution_logs` | `(user_id, created_at)` | Recent-logs filter for debugging |
