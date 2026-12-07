# API Architecture

## 1. Overview

FastAPI routes are grouped by resource. Every request goes through:

1. **CORS middleware** — configured in `app/main.py`.
2. **Pydantic validation** — automatic 422 on bad input.
3. **Service delegation** — route handler constructs a service and calls it; no business logic in the router.
4. **Consistent error envelope**:
   ```json
   { "detail": "message", "error_code": "DOC_VALIDATION_001" }
   ```

All paths are prefixed with `/api`. A trailing `/api` is proxied from the Vite dev server to FastAPI.

### Pagination

List endpoints use a consistent query pattern:
```
?page=1&page_size=20   (defaults: page=1, page_size=20, max page_size=100)
```
Response includes `meta: { page, page_size, total, total_pages }`.

---

## 2. Endpoint Groups

### 2.1 Users and Profiles

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| GET | `/api/users/me` | Get current (single) user + profile | — | `UserProfileResponse` |
| PUT | `/api/users/me` | Update display name, daily hours, level | `UpdateProfileRequest` | `UserProfileResponse` |

> No signup/login endpoints planned — single user for this demo. Stub exists for future extension.

### 2.2 Documents

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| POST | `/api/documents/upload` | Upload one document | Multipart form: `file`, `course_tag` | `DocumentResponse` (triggers async auto-tag) |
| GET | `/api/documents` | List documents, filter by course | `?course_tag=CS201&page=1&page_size=20` | Paginated `DocumentResponse`[] |
| GET | `/api/documents/{id}` | Get single document with chunks | — | `DocumentDetailResponse` |
| DELETE | `/api/documents/{id}` | Delete document + chunks + derived rows | — | `{ "deleted": true }` |
| GET | `/api/documents/{id}/chunks` | Retrieve extracted text chunks | — | `ChunkResponse[]` |

### 2.3 Homework Assistance

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| POST | `/api/homework` | Start a homework session | `HomeworkStartRequest { problem_text, subject? }` | `HomeworkResponse { steps, final_answer, confidence, conversation_id }` |
| GET | `/api/homework/{conversation_id}` | Retrieve full conversation history | — | `HomeworkSessionResponse` |
| POST | `/api/homework/{conversation_id}/follow-up` | Ask follow-up question | `HomeworkFollowUpRequest { message, focus_step? }` | `HomeworkResponse` |
| POST | `/api/homework/{conversation_id}/simplify-step` | "Explain step N simpler" | `SimplifyStepRequest { step_index }` | `HomeworkResponse` |

### 2.4 AI Notes

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| POST | `/api/notes/generate` | Generate notes from source | `NotesGenerateRequest { document_id?, source_text?, style }` | `NotesResponse` |
| GET | `/api/notes` | List notes | `?course_tag=&page=` | Paginated `NotesResponse`[] |
| GET | `/api/notes/{id}` | Get note detail | — | `NotesResponse` |
| PUT | `/api/notes/{id}` | Save inline edits | `NotesUpdateRequest { content, key_terms, topic_tags }` | `NotesResponse` |
| DELETE | `/api/notes/{id}` | Delete a note | — | `{ "deleted": true }` |

### 2.5 Flashcards

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| POST | `/api/flashcards/generate` | Generate cards from doc or note | `FlashcardGenerateRequest { source_document_id?, source_notes_id?, count, types[] }` | `FlashcardSetResponse` |
| GET | `/api/flashcards/sets` | List sets | `?page=` | Paginated `FlashcardSetResponse`[] |
| GET | `/api/flashcards/sets/{id}` | Get set with cards | — | `FlashcardSetDetailResponse` |
| GET | `/api/flashcards/due` | Get all cards due today | — | `FlashcardResponse[]` |
| POST | `/api/flashcards/{card_id}/review` | Record "forgot" or "remembered" | `FlashcardReviewRequest { remembered: bool }` | `FlashcardResponse` (with updated box/next_review) |
| DELETE | `/api/flashcards/sets/{id}` | Delete set + cards | — | `{ "deleted": true }` |

### 2.6 Quizzes and Test Preparation

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| POST | `/api/quizzes/generate` | Generate quiz from selected docs | `QuizGenerateRequest { document_ids[], num_questions, difficulty, question_types[] }` | `QuizResponse` |
| GET | `/api/quizzes` | List quizzes | `?page=` | Paginated `QuizResponse`[] |
| GET | `/api/quizzes/{id}` | Get quiz with questions | — | `QuizDetailResponse` |
| POST | `/api/quizzes/{id}/attempt` | Submit answers + grade + update mastery | `QuizAttemptRequest { answers: {question_index => student_answer} }` | `QuizAttemptResponse { score_percentage, per_question_results[], mastery_updates[] }` |
| GET | `/api/quizzes/attempts` | List my attempts history | `?quiz_id=&page=` | Paginated `QuizAttemptResponse`[] |

### 2.7 Study Planning

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| POST | `/api/planner/exams` | Add/update exams and regenerate plan | `ExamsUpsertRequest { exams: [{exam_date, course_name, difficulty}] }` | `StudyPlanResponse { daily_tasks[], rationale }` |
| GET | `/api/planner/today` | Get today's tasks | — | `StudyTaskResponse[]` |
| PATCH | `/api/planner/tasks/{id}` | Mark task completed or skipped | `TaskUpdateRequest { status }` | `StudyTaskResponse` |
| GET | `/api/planner/week` | Get this week's task calendar | — | `WeekPlanResponse { date -> StudyTaskResponse[] }` |
| POST | `/api/planner/regenerate` | Re-plan after falling behind | `RegenerateRequest { missed_days: int }` | `StudyPlanResponse` |

### 2.8 Learning Progress

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| GET | `/api/progress/dashboard` | Aggregated dashboard data | `?course_tag=&from_date=&to_date=` | `DashboardResponse { mastery_trend, retention_rate, quiz_scores, time_allocation }` |
| GET | `/api/progress/topics` | All topics with mastery scores | — | `LearningProgressResponse[]` |
| GET | `/api/progress/topics/{topic}` | Single topic detail + weak-area recommendations | — | `TopicDetailResponse` |

### 2.9 AI Tutor (Chat)

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| POST | `/api/agent/tutor` | Send a message to the tutor agent | `TutorRequest { conversation_id?, message, simplify? }` | `TutorResponse { response, follow_up_question, cited_sources[] }` |
| GET | `/api/agent/tutor/conversations` | List tutor conversations | — | `ConversationSummaryResponse[]` |
| GET | `/api/agent/tutor/{conversation_id}` | Get full conversation | — | `ConversationResponse` |
| DELETE | `/api/agent/tutor/{conversation_id}` | Clear conversation | — | `{ "deleted": true }` |

### 2.10 Agent Execution (Programmatic / Skill Metadata)

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| GET | `/api/agent/skills` | List all registered skills + descriptions + triggers | — | `SkillDescriptor[]` |
| POST | `/api/agent/invoke` | Generic skill invocation (for UI "run skill" buttons) | `AgentInvokeRequest { skill_name, skill_input }` | Agent-specific response |

### 2.11 Agent Logs

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| GET | `/api/logs/agent` | List execution logs (for debugging UI) | `?skill_name=&status=&from_date=&to_date=&page=` | Paginated `AgentLogResponse`[] |
| GET | `/api/logs/agent/{id}` | Get single log detail | — | `AgentLogDetailResponse` (full prompt + raw LLM output) |

---

## 3. TypeScript Frontend Contract

Each endpoint maps to a function in `frontend/src/api/*.ts`:

```typescript
// frontend/src/api/homework.ts
export const homeworkApi = {
  start: (body: HomeworkStartRequest) =>
    api.post<HomeworkResponse>('/homework', body),
  followUp: (conversationId: string, body: HomeworkFollowUpRequest) =>
    api.post<HomeworkResponse>(`/homework/${conversationId}/follow-up`, body),
  // ...
}
```

Shared types live in `frontend/src/types/` as a direct mirror of Pydantic models. This is maintained manually (no code-gen at this stage).

---

## 4. Error Code Namespace

Error codes follow a `{RESOURCE}_{CATEGORY}_{NNN}` pattern so they can be grepped:

| Prefix | Example | Meaning |
|--------|---------|---------|
| `DOC_VALIDATION_*` | `DOC_VALIDATION_001` | Upload validation failed |
| `AGENT_LLM_*` | `AGENT_LLM_002` | LLM provider timed out |
| `AGENT_ORCH_*` | `AGENT_ORCH_003` | Intent didn't match any skill |
| `FLASHCARD_SRS_*` | `FLASHCARD_SRS_001` | Invalid box value |
| `QUIZ_GRADE_*` | `QUIZ_GRADE_002` | Mismatch between question_type and answer |
| `PROGRESS_MASTERY_*` | `PROGRESS_MASTERY_001` | Invalid mastery update signal |
