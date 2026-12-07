# Personalization Design — Step 9

How saved memories turn into tailored answers, plans and progress reports —
without inventing facts, exposing private memories, or letting stored text
override instructions.

---

## 1. Pipeline

```mermaid
flowchart TD
    A[Student Request] --> B[Authentication<br/>JWT → user_id]
    B --> C[Agent Orchestrator<br/>validate message + classify intent]
    C --> D[Memory Manager<br/>recall(query, intent)]
    D --> E{Personalization<br/>enabled?}
    E -- no --> F[Relevant Memory = ∅]
    E -- yes --> G[Rank enabled memories<br/>keyword overlap + type weight<br/>+ subject match + importance]
    G --> H[Relevant Memory<br/>bounded, user-scoped]
    F --> I[Select Skill]
    H --> I
    I --> J[Skill builds prompt<br/>memory fenced as untrusted data]
    J --> K[Tools]
    K --> L[LLM Provider<br/>mock or OpenAI-compatible]
    L --> M[Response validation]
    M --> N[Response to student<br/>memories_used count only]
    N --> O[Optional Memory Update<br/>student-authored or derived from records]
    O --> P[Execution Log]
```

Failure isolation is part of the design: if `recall` raises, the orchestrator
logs a warning and continues with no memories, so the student still gets an
answer.

---

## 2. What each skill receives

`SkillContext.memory` is the only channel; skills never query the memory table
directly.

```python
@dataclass(frozen=True)
class MemoryItem:
    id: int
    category: str          # mirrors memory_type for prompt rendering
    content: str
    topic_tags: str
    importance: float
    memory_type: str = "interaction"
    subject: str = ""
```

The prompt template renders each item inside a delimited CONTEXT block labelled
as reference data, e.g.

```
<<<CONTEXT
- [learning_preference] Prefers step-by-step explanations with worked examples.
- [academic_context] Preparing for a biology final.
CONTEXT>>>
```

This is why stored text cannot act as an instruction: it is declared data and
placed after the system rules.

---

## 3. Personalised AI responses

Requirement: a stored preference must influence the answer without revealing
the memory database.

Behaviour implemented:

1. `learning_preference` memories are **always** eligible for any intent (up to
   2, highest importance first), because "how to explain" applies to any
   question. This is what makes "Explain recursion to me." pick up "prefers
   step-by-step explanations" even though the words do not overlap.
2. `profile` / `academic_context` / `interaction` memories still require
   lexical overlap, so unrelated notes (e.g. "plays basketball") are not
   injected into a biology question.
3. The response reports `memories_used` (count) and
   `personalization_enabled`; content is never echoed back.
4. If the mock provider is active, the existing "deterministic mock" warning
   still appears — personalization does not change that disclosure.

Verified in tests (see `docs/testing/memory-test-results.md`):

- preference present → `context.memory` contains it;
- personalization disabled → `context.memory == []`;
- basketball profile memory → not retrieved for "cell organelles step by step".

---

## 4. Personalised study planner

`StudyPlannerSkill` now reads real student context in this order:

| Input | Source | Fallback |
|---|---|---|
| Deadline | `options.deadline` → parsed from the message | 7-day horizon + warning |
| Daily hours | `options.daily_hours` → message → **`user_profiles.daily_study_hours`** | config default + warning |
| Subjects | `options.subjects` → message → **`academic_context` / `profile` memories** | "General Study" + warning |
| Focus areas | **`progress` memory** derived from `learning_progress` (mastery < 50) | none |
| Goal | `options.goal` | none |
| Difficulty | `options.difficulty` | 3/5 |

The response shows the daily budget, the goal, and (when present) "Focus areas
from your records: …". The metadata records `focus_topics` and a
`personalized` flag.

Nothing is invented: hourly budget comes from the student's profile or the
request, and focus topics come from actual mastery rows.

---

## 5. Personalised progress analysis

`ProgressAnalysisSkill` already computed everything from the student's own
rows (`learning_progress`, `quiz_attempts`, `study_tasks`, `flashcard_sets`).
Step 9 adds:

- a **"How you prefer to study"** section listing the student's
  `learning_preference` memories (max 5), with a note that these come from
  saved memories and can be switched off;
- preference awareness in recommendations via the same retrieved context;
- unchanged honesty rule: with no records the skill says
  "**Not enough data yet.**" and refuses to estimate scores or hours.

Strong topics (≥70 mastery) and weak topics (<50 mastery) are computed from
real rows only.

---

## 6. Derived progress memory

Rather than storing an AI claim like "this student is weak at algebra", the
service builds a transient `progress` item at retrieval time for planning and
progress intents:

```
Weak topics: Algebra | Strong topics: Biology
```

It is generated from `learning_progress` rows for the authenticated user, has
`id = 0` (not persisted), and disappears if the underlying records change. No
progress memory is fabricated when there are no records.

---

## 7. Consent model

| State | View memories | Add/edit/delete | Used by agent |
|---|---|---|---|
| Personalization **on** (default) | ✅ | ✅ | ✅ |
| Personalization **off** | ✅ | ✅ | ❌ |

Turning it off is immediate for the next request — there is no cached context.
Documented in the Settings UI next to the switch.

---

## 8. Frontend

`Settings → Personalization & Memory`:

- switch bound to `PATCH /api/v1/memory/settings`;
- list with type/subject/<disabled> badges and importance;
- add/edit modal (type, content ≤ 2,000 chars, optional subject and tags);
- per-row delete and clear-all, both behind confirmation modals;
- the counters `stored_memories / max_memories` come from the API.

The chat page shows "Memory: N used (personalization off)" on each answer.

---

## 9. Limitations

- Ranking is lexical, not semantic; synonyms are not matched. Embeddings are a
  planned extension at `policies.relevance_score`.
- Preferences are included up to 2 per request; a student with many
  preferences may not see all of them applied.
- Progress memory is computed at request time rather than persisted, so it does
  not appear in the Settings list (it is not student-authored data).
- A failed memory read yields no personalization for that request; it is logged
  but not surfaced as an error.
