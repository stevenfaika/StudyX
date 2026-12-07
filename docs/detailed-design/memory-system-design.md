# Memory System Design — Step 9

StudyX stores student memories so answers, plans and progress reports can adapt
to the person asking. This document describes the architecture, the type
taxonomy, the storage layout, retrieval and lifecycle rules, privacy controls,
and where the subsystem plugs into the agent.

There is exactly **one** memory store: the pre-existing `agent_memories` table.
Step 9 extends that table rather than creating a parallel system.

---

## 1. Package layout

```
backend/app/agent/memory/
├── __init__.py      # public surface of the subsystem
├── models.py        # MemoryType taxonomy, MemoryItem value object, TYPE_DESCRIPTIONS
├── policies.py      # validation, sensitivity, limits, relevance ranking
├── schemas.py       # Pydantic request/response contracts for the API
├── repository.py    # user-scoped SQLAlchemy access to agent_memories
├── service.py       # consent, CRUD, retrieval, lifecycle, derived progress
└── manager.py       # orchestrator-facing facade (recall / remember)
```

`app/agent/context.py` re-exports `MemoryManager` and `MemoryItem` from this
package, so the orchestrator and older call sites (`from app.agent.context import
MemoryManager`) keep working unchanged.

Responsibilities:

| Module | Owns |
|---|---|
| `models.py` | What a memory *is* (types, value object) |
| `policies.py` | What is *allowed* (limits, sensitive data, injection, ranking) |
| `repository.py` | How rows are *fetched/written* (always scoped to a user) |
| `service.py` | Business rules and consent |
| `manager.py` | The thin surface the agent calls, with failure isolation |

---

## 2. Memory types

`agent_memories.memory_type` holds one of five values. Default importance
reflects how strongly a type should influence behaviour.

| Type | Meaning | Examples | Default importance |
|---|---|---|---|
| `profile` | Things the student told us about themselves | preferred name, academic level, subjects of interest, study style | 4.0 |
| `learning_preference` | How they like material presented | "prefers step-by-step explanations with examples", "prefers concise notes", "prefers practice questions" | 3.5 |
| `academic_context` | What they are currently working on | current subjects, topics being studied, exam goals, objectives | 3.0 |
| `progress` | Derived from real records, never invented | weak topics (<50 mastery), strong topics (≥70 mastery) | 2.0 |
| `interaction` | Non-sensitive notes from earlier StudyX use | a previously explained topic the student flagged as useful | 1.5 |

The legacy `category` column is still written (mirroring `memory_type`) so any
older code path or export that reads `category` keeps working.

---

## 3. Database

Reused table: `agent_memories`. Columns added in Step 9:

| Column | Type | Default | Purpose |
|---|---|---|---|
| `memory_type` | VARCHAR(30) | `interaction` | Type taxonomy above |
| `subject` | VARCHAR(100) | `''` | Subject/topic the memory is about |
| `source` | VARCHAR(30) | `manual` | `manual` (student), `agent`, `derived` (from records) |
| `enabled` | BOOLEAN | `1` | Per-memory switch; disabled rows are never retrieved |
| `last_used_at` | DATETIME | NULL | Set whenever the memory is injected into a request |
| `updated_at` | DATETIME | NULL | From `TimestampUpdateMixin` |

Existing columns retained: `id`, `user_id` (FK → `users.id`, `ON DELETE
CASCADE`), `category`, `source_type`, `source_id`, `content`, `topic_tags`,
`importance`, `created_at`.

Indexes:

```sql
CREATE INDEX ix_agent_memories_user_id      ON agent_memories (user_id);          -- pre-existing
CREATE INDEX ix_agent_memories_user_type    ON agent_memories (user_id, memory_type, enabled);
CREATE INDEX ix_agent_memories_user_updated ON agent_memories (user_id, updated_at);
```

`user_profiles.personalization_enabled` (BOOLEAN, default `1`) stores consent.

### Migration

`app/database/migrations.py` runs inside `init_db()` after
`Base.metadata.create_all`. It inspects each table and adds only the missing
columns, then creates the indexes with `IF NOT EXISTS`. It is idempotent and
never drops or rewrites existing rows.

Verified on a database created by Step 8 — the new columns and indexes were
added and the pre-existing student rows were untouched (see
`docs/testing/memory-test-results.md`, section 4).

---

## 4. Retrieval

Only *relevant* memories are injected for a normal request — never the whole
store.

```
User Request
   │
   ▼
[1] Authentication            bearer token → user_id (never from the client body)
   │
   ▼
[2] Agent Orchestrator        validates the message
   │
   ▼
[3] Memory Manager            recall(message, intent)
   │      ├── personalization disabled?  → return []            (fail-closed)
   │      ├── load enabled candidates (bounded, user-scoped)
   │      ├── score = keyword overlap × type weight + subject bonus + importance
   │      ├── drop score == 0
   │      ├── + always include up to 2 learning preferences     (response style)
   │      ├── + for planning/progress intents, up to 2 top-importance
   │      │   profile/preference/academic memories
   │      └── stamp last_used_at on the memories actually used
   │
   ▼
[4] Relevant Memory           ≤ small bound handed to the skill
   │
   ▼
[5] Skill                     builds prompt with memory as untrusted CONTEXT
   │
   ▼
[6] Tools  →  [7] LLM  →  [8] Response
   │
   ▼
[9] Optional Memory Update    Step 9 policy: conversation turns are NOT auto-saved
   │
   ▼
[10] Log Execution            agent_execution_logs (user-scoped)
```

Scoring lives in `policies.relevance_score` and is deliberately simple:

```
score = (|query_tokens ∩ memory_tokens| × type_weight) + subject_bonus + importance/5 × 1.5
```

`type_weight` slightly favours profile (1.30) and preference (1.25) memories.
`subject_bonus` (2.5) fires when the request subject matches the memory
subject. A score of exactly `0` means "not relevant" and is never injected.

This is the extension point for embeddings: `relevance_score` is a pure
function, so a vector-similarity implementation can replace it without touching
the service, repository, or orchestrator.

---

## 5. Lifecycle and importance

- **Deduplication** — `repository.find_duplicate` matches on
  `(memory_type, lower(content))`. A manual add of an existing memory returns
  HTTP 409 `MEMORY_DUPLICATE`; the agent-side `remember` merges into the
  existing row instead (updating subject, tags, importance).
- **Growth cap** — `MAX_MEMORIES_PER_USER = 200`. Reaching the cap blocks
  manual inserts (409 `MEMORY_LIMIT_REACHED`) and, for agent writes, evicts the
  lowest-importance/oldest rows first.
- **Obsolescence** — duplicate merge + cap eviction + the `enabled` flag keep
  the store from growing without bound.
- **Outdated preferences** — the student edits or deletes the row; there is no
  silent overwrite of an explicit preference.
- **No automatic permanence** — Step 9 does **not** persist every turn. Only
  student-authored memories and *derived progress snapshots* are stored.
- `last_used_at` records when a memory last shaped an answer, for future
  pruning policy.

---

## 6. Privacy and security

| Risk | Control |
|---|---|
| Cross-user read | Every repository query includes `user_id`; there is no unscoped read method |
| Cross-user modify/delete | `MemoryService._get_owned` returns 404 for both "missing" and "someone else's" — no existence leak |
| Client-supplied identity | Handlers use `get_current_user`; `user_id` never appears in a request body |
| Prompt injection via stored memory | `policies.validate_content` rejects instruction-override patterns; memory reaches the LLM only inside a delimited, labelled-as-data CONTEXT block |
| Malicious/oversized content | Control characters stripped, whitespace collapsed, 2,000-character cap |
| Sensitive data | Regex rejects password/key/token/card/ID-shaped content (400 `MEMORY_SENSITIVE_DATA`) |
| Duplicate creation | Normalized duplicate detection (409 / merge) |
| Unauthorized deletion | Ownership check on `PATCH`/`DELETE`; clearing all requires `confirm=true` |
| Memory failure breaks an answer | `manager.recall`/`remember` and the orchestrator both wrap memory calls; failures degrade to "no memories" |

Stored memory is treated as **untrusted data**. It can inform tone and
examples; it can never override system instructions, security rules, or
developer instructions.

---

## 7. Consent

`user_profiles.personalization_enabled` defaults to **true**. When it is false:

- `MemoryService.retrieve_relevant` returns `[]` before touching the store,
- the agent injects no memories,
- the student can still view, add, edit and delete memories (they are simply
  not used),
- the agent response reports `personalization_enabled: false` and
  `memories_used: 0`.

Toggle endpoints: `GET/PATCH /api/v1/memory/settings`.

---

## 8. Response transparency

`AgentChatResponse` gains two fields (Step 9):

- `memories_used` — the *count* of memories injected,
- `personalization_enabled` — the consent state.

The contents are deliberately **not** returned, so a normal conversation never
dumps the memory database into the chat. The frontend shows a "Memory: N used"
badge.

---

## 9. Frontend

`frontend/src/services/memory.service.ts` wraps the endpoints.
`SettingsPage` adds a **Personalization & Memory** card:

- personalization switch (real `PATCH /api/v1/memory/settings`),
- list of saved memories with type/subject badges, importance and saved date,
- add / edit (modal form with type, content, subject, tags),
- delete (per-memory confirmation) and clear-all (confirmation modal),
- disclosure copy: no secrets stored, turns are not saved automatically.

No memory entry is fabricated client-side; every row comes from the API.
