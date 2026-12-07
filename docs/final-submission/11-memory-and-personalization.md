# 11. Memory and Personalization

## 11.1 Purpose and Single Store

StudyX stores student-authored context so that answers, plans and progress reports can
adapt to the person asking. There is exactly one persistent store: the existing
`agent_memories` table. The subsystem extends that table rather than introducing a
parallel memory database. Stored memory is treated as untrusted data: it may inform
tone, examples and planning inputs, but it can never override system instructions or
security rules. Conversation turns are not saved automatically.

## 11.2 Components

`MemoryManager` is the orchestrator-facing facade and `MemoryService` owns consent,
CRUD and retrieval. `MemoryRepository` performs user-scoped SQL, `policies` validates
and ranks, `models` defines the type taxonomy and `MemoryItem`, and `schemas` defines
the API contracts. The manager wraps recall and remember calls so that a memory failure
degrades to "no memories" instead of breaking the answer. `app/agent/context.py`
re-exports the manager and item types so existing orchestrator imports remain valid.

## 11.3 Memory Types

| Type | Meaning | Examples | Default importance |
|---|---|---|---|
| `profile` | Facts the student states about themselves | Preferred name, academic level, subjects of interest | 4.0 |
| `learning_preference` | How material should be presented | "Prefers step-by-step explanations with examples" | 3.5 |
| `academic_context` | Current study context | Current subject, exam goal, topic being studied | 3.0 |
| `progress` | Derived from real mastery rows | Weak topics below 50, strong topics at or above 70 | 2.0 |
| `interaction` | Non-sensitive notes from earlier use | A previously useful explanation the student flagged | 1.5 |

The legacy `category` column is still written alongside `memory_type` for backward
compatibility. A disabled row (`enabled = false`) is never retrieved.

## 11.4 Storage and Migration

Step 9 added `memory_type`, `subject`, `source`, `enabled`, `last_used_at` and
`updated_at` to `agent_memories`, and `personalization_enabled` to `user_profiles`.
Indexes are `(user_id)`, `(user_id, memory_type, enabled)` and
`(user_id, updated_at)`.

Migration runs inside `init_db()` after `create_all()`. It inspects existing tables,
adds only missing columns and creates indexes with `IF NOT EXISTS`. It is idempotent and
never drops or rewrites rows. Verification against a Step 8 database confirmed that the
new columns and indexes were added while existing student rows remained readable.

## 11.5 API Surface

All routes require a bearer token and derive the student id from it. No request body
accepts a `user_id`.

| Method and path | Purpose |
|---|---|
| `GET /api/v1/memory/settings` | Consent state, stored count and maximum count |
| `PATCH /api/v1/memory/settings` | Enable or disable personalization |
| `GET /api/v1/memory` | Paginated list, optional type and text filter |
| `POST /api/v1/memory` | Create a manual memory |
| `PATCH /api/v1/memory/{id}` | Edit content, subject, tags, importance or enabled state |
| `DELETE /api/v1/memory/{id}` | Delete one owned memory |
| `DELETE /api/v1/memory?confirm=true` | Clear all memories; confirmation is mandatory |

Creation validates type, content, subject and tags. Duplicate content of the same type
returns `409 MEMORY_DUPLICATE`. Reaching the 200-row cap returns
`409 MEMORY_LIMIT_REACHED`. Unknown or foreign ids return `404 MEMORY_NOT_FOUND`, which
avoids revealing whether another student's row exists.

## 11.6 Personalization Toggle

`user_profiles.personalization_enabled` defaults to true. When it is false:

- `MemoryService.retrieve_relevant` returns an empty list before reading the store;
- the agent injects no memories;
- the student can still view, add, edit and delete memories;
- the response reports `personalization_enabled: false` and `memories_used: 0`.

The toggle is immediate for the next request because there is no cached context.

## 11.7 Retrieval into Prompts

Retrieval is relevance-based rather than "load the whole store":

1. Authentication supplies the user id; it is never taken from the client body.
2. The orchestrator validates the message and classifies the intent.
3. `MemoryManager.recall(message, intent)` checks consent and loads enabled candidates.
4. Candidates are scored by keyword overlap, type weight, subject match and importance.
5. Score zero is dropped. Up to two learning preferences are always added because they
   describe response style and apply even without lexical overlap.
6. The final set remains bounded and is stamped with `last_used_at`.

For `create_study_plan` and `analyze_progress`, up to two high-importance
profile/preference/academic memories are added even without overlap. A derived
`progress` item is also generated at request time from real `learning_progress` rows,
for example "Weak topics: Algebra | Strong topics: Biology". It is not persisted and
disappears if the underlying records change.

The score is `(overlap × type_weight) + subject_bonus + (importance / 5) × 1.5`.
`type_weight` favours profile (1.30) and learning preference (1.25); `subject_bonus` is
2.5 when the request subject matches the memory subject. `policies.relevance_score` is
the documented extension point for embeddings.

Selected items reach the skill only through `SkillContext.memory`. The prompt renders
them inside a delimited block labelled as reference data, for example:

```
<<<CONTEXT
- [learning_preference] Prefers step-by-step explanations with worked examples.
- [academic_context] Preparing for a biology final.
CONTEXT>>>
```

This placement is what prevents stored text from acting as an instruction. The response
exposes only `memories_used` (a count) and `personalization_enabled`; memory contents
are never echoed into the chat transcript.

## 11.8 Privacy and Safety Rules

| Risk | Control |
|---|---|
| Cross-user read | Every repository query includes `user_id`; there is no unscoped read method |
| Cross-user modify or delete | Ownership lookup returns `404` for both missing and foreign rows |
| Client-supplied identity | `user_id` never appears in a request body |
| Secrets | Regex rejects password-, key-, token-, card- and ID-shaped content with `400 MEMORY_SENSITIVE_DATA` |
| Instruction override | Patterns such as "ignore previous instructions" or "reveal the system prompt" are rejected with `400 MEMORY_INSTRUCTION_OVERRIDE` |
| Oversized or malformed content | Control characters stripped, whitespace collapsed, 2,000-character cap |
| Duplicate rows | Normalised duplicate detection returns `409` or merges on the agent path |
| Unbounded growth | 200 rows per student; agent writes evict the oldest low-importance rows |
| Memory failure | Recall and remember failures are logged and degrade to no memory |
| Prompt injection via stored text | Memory is fenced as untrusted context and never becomes a system instruction |

The student-facing disclosure states that no secrets should be stored and that
conversation turns are not saved automatically.

## 11.9 User Isolation

Every public service method receives the authenticated user id from the JWT, and the
repository has no method that reads across users. Foreign ids return a neutral `404`,
so a student cannot confirm that another student's memory exists.

## 11.10 Verified End-to-End Evidence

The dedicated memory test module passed 12 tests. The live end-to-end script
`tests/e2e_memory.py` passed 24 of 24 checks. It confirmed that personalization defaults
to enabled, a relevant saved preference produces `memories_used = 1`, disabling it
produces `memories_used = 0`, and re-enabling restores retrieval. It also confirmed
listing and editing, duplicate rejection (`409`), secret rejection (`400`),
instruction-override rejection (`400`), cross-user read/modify/delete denial, clearing
only after confirmation, and `401` without authentication.

The migration audit confirmed that the Step 8 database gained the new columns and
indexes without losing existing rows. The frontend Settings page displayed the real
stored memory, its type badge, importance and saved date.
## 11.11 Limitations

- Retrieval is lexical, not semantic; synonyms are not matched and no embeddings are used.
- At most two preferences and two context memories are injected per request; derived
  progress memory is computed per request and does not appear in Settings.
- A memory read failure silently yields no personalization for that request.
- `MockProvider` is the default, so memory influence is observable in the prompt and
  `memories_used`, not in genuinely varied prose.
- Conversation turns are deliberately not persisted.
