# Custom Skills Test Cases (Step 5)

**Test module:** `backend/tests/test_skills.py`
**Total test cases:** 47
**Provider used:** `MockProvider` (deterministic) plus a local `ScriptedProvider`
that returns canned structured JSON. No paid API key and no network calls.

Each test runs against a fresh in-memory SQLite database (`db_session` fixture),
so persistence and isolation assertions read real ORM rows.

---

## 1. Registration and routing

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-01 | All six skills registered | Build the default registry | Contains `homework_helper`, `ai_notes`, `flashcards`, `test_prep`, `study_planner`, `progress_analysis`, `general_question`; length = 7 |
| TC-S5-02 | Route `homework_help` | `find_by_intent("homework_help")` | Returns `homework_helper` |
| TC-S5-03 | Route `generate_notes` | `find_by_intent("generate_notes")` | Returns `ai_notes` |
| TC-S5-04 | Route `generate_flashcards` | `find_by_intent("generate_flashcards")` | Returns `flashcards` |
| TC-S5-05 | Route `test_preparation` | `find_by_intent("test_preparation")` | Returns `test_prep` |
| TC-S5-06 | Route `create_study_plan` | `find_by_intent("create_study_plan")` | Returns `study_planner` |
| TC-S5-07 | Route `analyze_progress` | `find_by_intent("analyze_progress")` | Returns `progress_analysis` |
| TC-S5-08 | Route `tutor_question` | `find_by_intent("tutor_question")` | Returns `general_question` |
| TC-S5-09 | Orchestrator routes homework | Message `help me solve this equation step by step` | `selected_skill = homework_helper` |
| TC-S5-10 | Orchestrator routes notes | Message `generate notes for chapter 3` | `selected_skill = ai_notes` |
| TC-S5-11 | Orchestrator routes flashcards | Message `make flashcards for biology` | `selected_skill = flashcards` |
| TC-S5-12 | Orchestrator routes test prep | Message `quiz me on biology` | `selected_skill = test_prep` |
| TC-S5-13 | Orchestrator routes planner | Message `create a study plan for my finals` | `selected_skill = study_planner` |
| TC-S5-14 | Orchestrator routes progress | Message `how am i doing in biology` | `selected_skill = progress_analysis` |

## 2. HomeworkHelperSkill

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-15 | Explains with a working provider | Scripted provider, derivative message | Text contains `Step 1`; subject = `Mathematics`; `fallback=false`; one `homework_sessions` row for the user |
| TC-S5-16 | Mock output is labelled and not fabricated | MockProvider, integral message | Text contains "no real AI model was used" and "did **not** generate"; `fallback=true`; warning mentions MockProvider |
| TC-S5-17 | Invalid input rejected | `validate_input("   ")` and `validate_input("hi")` | Both raise `AgentValidationError` |

## 3. AINotesSkill

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-18 | Generates and persists notes | Scripted provider + `source_text`, title `Photosynthesis` | Response contains `Saved as note`; one `notes` row owned by the user; `metadata.note_id` matches; `requires_sources=true` with refs |
| TC-S5-19 | Mock fallback quotes the source | MockProvider + `source_text` | Response contains `Fallback mode` and a verbatim source sentence; `fallback=true`; note persisted |
| TC-S5-20 | Rejects insufficient material | MockProvider, message only | Raises `SkillUnavailableError` |
| TC-S5-21 | Enforces document ownership | Document owned by user A, request by user B | Raises `AgentValidationError` |

## 4. FlashcardSkill

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-22 | Creates and saves cards | Scripted provider, `count=2`, `difficulty=easy` | `card_count=2`, `difficulty=easy`; one `flashcard_sets` row and two `flashcards` rows, all owned by the user; `card_type=QA` |
| TC-S5-23 | Retrieval and review are user-scoped | User A creates cards; user B lists and reviews | A sees `Set #<id>`; B sees "no flashcard sets"; B's review raises `AgentValidationError`; A's review moves the card to box 2 |
| TC-S5-24 | Mock requires material | MockProvider, topic-only message | Raises `SkillUnavailableError` |

## 5. TestPrepSkill

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-25 | Generates a quiz and grades 100% | Scripted provider creates 3 questions; submit `A`, `true`, full short answer | `score_percentage=100.0`, `correct_count=3`, no weak topics; one `quiz_attempts` row owned by the user |
| TC-S5-26 | Wrong answers report weak topics | Submit `B`, `false`, `no idea` | Score `0.0`; weak topics = `Photosynthesis`, `Calvin cycle`, `Respiration` |
| TC-S5-27 | Cross-user submission blocked | User A's quiz id submitted by user B | Raises `AgentValidationError`; no attempt written for B |

## 6. StudyPlannerSkill

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-28 | Respects the daily budget | 2 subjects, deadline +6 days, 2 h/day | Tasks exist; every date's total minutes ≤ 120; two plans; `daily_minutes=120`; `deadline_assumed=false` |
| TC-S5-29 | Marks a task complete | `action=complete_task` on a generated task | `status=completed`, `completed_at` set, persisted |
| TC-S5-30 | Labels assumptions | Message only, no options | `deadline_assumed=true`, `hours_assumed=true`, warning mentions 7-day assumption, plan course = `General Study` |

## 7. ProgressAnalysisSkill

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-31 | Insufficient data | New user, no records | `insufficient_data=true`, response contains "Not enough data", `data_points=0` |
| TC-S5-32 | Uses actual records only | Seed mastery 85/35, one 50% attempt, 2 tasks (1 done), 4 card reviews | `average_mastery=60.0`, `average_quiz_score=50.0`, `task_completion_rate=50.0`, `composite_indicator=55.0`, strong = Biology, weak = Calculus |
| TC-S5-33 | Isolated per student | User A has 90% mastery; user B asks for progress | B gets `insufficient_data=true` |

## 8. Failure handling, structure, API

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-34 | Provider failure logged and raised | `FailingProvider` + homework message through orchestrator | Raises `LLMProviderError`; one `agent_execution_logs` row with status `error` and the failure message |
| TC-S5-35 | Structured output is valid | Flashcard skill with scripted provider | `metadata.flashcard_set_id` is an int, `card_count=2`, text non-empty, no warnings |
| TC-S5-36 | API accepts skill options | `POST /api/v1/agent/chat` with `options.source_text` | 200; `success=true`; `selected_skill=ai_notes`; response contains `Saved as note` |
| TC-S5-37 | Skills endpoint lists the six skills | `GET /api/v1/agent/skills` | 200; contains all six new skill names |

## 9. Common validation and provider failures

| ID | Test | Setup / action | Expected result |
|---|---|---|---|
| TC-S5-38 | `homework_helper` rejects empty input | `validate_input("   ")` | Raises `AgentValidationError` |
| TC-S5-39 | `ai_notes` rejects empty input | `validate_input("   ")` | Raises `AgentValidationError` |
| TC-S5-40 | `flashcards` rejects empty input | `validate_input("   ")` | Raises `AgentValidationError` |
| TC-S5-41 | `test_prep` rejects empty input | `validate_input("   ")` | Raises `AgentValidationError` |
| TC-S5-42 | `study_planner` rejects empty input | `validate_input("   ")` | Raises `AgentValidationError` |
| TC-S5-43 | `progress_analysis` rejects empty input | `validate_input("   ")` | Raises `AgentValidationError` |
| TC-S5-44 | Homework provider outage propagates | `FailingProvider` + homework request | Raises `LLMProviderError` |
| TC-S5-45 | Notes provider outage propagates | `FailingProvider` + `source_text` | Raises `LLMProviderError` |
| TC-S5-46 | Flashcard provider outage propagates | `FailingProvider` + `source_text` | Raises `LLMProviderError` |
| TC-S5-47 | Test-prep provider outage propagates | `FailingProvider` + `source_text` | Raises `LLMProviderError` |

Planner and progress analysis deliberately catch `LLMProviderError` for their
optional narrative/rationale and fall back to deterministic text (with a
warning), because their core output does not depend on the model.

## Out of scope for this test module

- Real OpenAI-compatible API calls (no paid key; provider behaviour covered by
  Step 4 tests and the scripted provider).
- PDF parsing/OCR.
- Frontend interaction.
- Multi-turn conversation persistence.
