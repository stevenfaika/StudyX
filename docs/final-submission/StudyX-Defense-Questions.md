# StudyX Project Defense – Question Bank

**Purpose:** Preparation for the final project defense.
**Rule:** Every answer below matches the actual implementation. Where a
capability is limited or not implemented, the answer says so.

---

## A. Project and requirements

### 1. Why did you choose StudyX?

Because it addresses problems I experience as a student, and it exercises the
full software engineering lifecycle: requirements, architecture, implementation,
security, testing, and documentation. It also offered a genuine AI-agent
engineering challenge rather than a single API call.

### 2. What problem does StudyX solve?

It integrates homework help, note generation, flashcards, practice tests,
study planning, progress analysis, document management, and personalisation into
one authenticated workspace. It reduces the fragmentation of using many
disconnected tools and gives students feedback on their actual progress.

### 3. Who are the target users?

Primarily individual university students who need to understand material,
revise efficiently, and prepare for exams. A secondary user is a part-time
student with limited study time. Administrators/developers run the evaluation
harness; they are not a separate account type but are controlled by an email
allow-list.

### 4. What is included in the scope and what is excluded?

Included: eight study modules, authentication, per-user isolation, six agent
skills, nine tools, memory, and a harness. Excluded: multi-user classrooms,
teacher dashboards, native mobile apps, OCR, embedding search, multi-turn
conversation memory, and production operations features.

### 5. How did you gather and validate requirements?

I analysed the study workflow, defined functional and non-functional
requirements, wrote use cases and acceptance criteria, and verified them through
automated tests, live HTTP checks, and browser testing. The Step 11 report maps
each requirement family to evidence.

### 6. What are the main non-functional requirements?

Security (bcrypt, JWT, ownership checks), performance (local reads in tens of
milliseconds), usability (loading/error/empty states), maintainability (layered
architecture, typed contracts), and testability (isolated databases and a
provider boundary).

---

## B. Architecture and technology

### 7. Why use React?

React provides a component model suited to a multi-page application with shared
layout and UI primitives. Combined with TypeScript, it catches many integration
errors at compile time, and its ecosystem (React Router, Recharts, React Hook
Form) covers routing, charts, and form validation without custom infrastructure.

### 8. Why use FastAPI?

FastAPI gives typed request/response models through Pydantic, async request
handling, dependency injection for authentication, and automatic OpenAPI
documentation. That reduced boilerplate and made the API contract explicit for
the frontend.

### 9. Why use SQLite?

SQLite makes the project self-contained and easy to demonstrate: no database
server, no credentials, and a single file that can be replaced for isolated
tests. For a single-user course project this is appropriate. For concurrent
production use, PostgreSQL would be a better choice.

### 10. Why use SQLAlchemy instead of raw SQL?

SQLAlchemy provides parameterised ORM queries, typed relationships, and
transaction handling, which reduces SQL-injection risk and keeps the code
maintainable. The only raw SQL is idempotent migration DDL built from fixed
internal definitions, not user input.

### 11. Why a monolith rather than microservices?

The project is deployed by one developer for a course demonstration. A monolith
keeps deployment and debugging simple. Internally, it is layered (API, services,
agent, data), so boundaries are clear. Microservices would add operational
complexity without a demonstrated benefit at this scale.

### 12. Explain the six-layer architecture.

The layers are: React frontend; FastAPI API; business services; AI agent;
data access with SQLAlchemy/SQLite; and the LLM provider boundary. Each layer
has one responsibility, and dependencies point downward. The agent layer is
isolated so it can be tested without the HTTP layer.

### 13. How does the frontend communicate with the backend?

Through typed Axios service modules under `/api/v1`, with Bearer-token
authentication. Errors are normalised into a consistent shape. CORS is
restricted to configured frontend origins.

### 14. How is authentication implemented?

Passwords are hashed with bcrypt (cost 12). Login issues a JWT signed with
HS256 and a 60-minute expiry. A FastAPI dependency validates the token and
resolves the current user. Protected routes reject missing, malformed, or
expired tokens with 401.

### 15. How is authorisation enforced?

Every user-owned table has a `user_id`. Services check ownership before reading,
updating, or deleting. List queries filter by the authenticated user. The
frontend also hides actions, but the server is the authority. Cross-user tests
return 403 or 404 across all resource families.

---

## C. AI agent

### 16. What is an AI agent in this project?

It is a controlled request pipeline, not an autonomous loop. The Agent
Orchestrator validates input, classifies intent, selects a skill, retrieves
memories, composes a prompt, executes the skill and tools, validates output,
returns metadata, and logs the run.

### 17. How does the Agent Orchestrator work?

The nine steps are: validate request; classify intent; select skill; retrieve
memories (if enabled); compose prompt; execute skill and tools; validate output;
return response with intent/skill/provider; log execution. The pipeline is the
same for every chat request.

### 18. What is a skill?

A skill is a complete workflow for one intent. It validates input, may call
tools, produces a structured result, and persists domain data. Examples:
HomeworkHelperSkill saves a homework session; FlashcardSkill creates card sets
with spaced-repetition boxes.

### 19. What is a tool?

A tool is a narrow capability with a typed input schema, a timeout, and typed
failures. Tools perform side effects such as reading a PDF, searching document
chunks, evaluating arithmetic, or persisting a plan. They are reusable by
multiple skills.

### 20. How are skills different from tools?

A skill decides *what workflow to perform* and owns the user-facing result and
persistence. A tool performs *one atomic operation*. For example, TestPrepSkill
owns quiz generation, grading, and attempts, while `quiz_generator` is the tool
that builds questions. Skills orchestrate; tools execute.

### 21. How does intent classification work?

It is rule-based: keyword and pattern matching over the message, returning one
of nine intents with a confidence score. It is deterministic and fast, and all
nine intents plus an ambiguous input were tested. The limitation is that
unusual phrasing may fall back to `general_question`.

### 22. Why not use the LLM itself for intent classification?

That would add latency and non-determinism to a step that can be solved
reliably with rules for this scope, and it would make tests depend on a paid
provider. The classifier is isolated, so an LLM classifier could replace it
later without changing skills.

### 23. What are the nine intents and which skills handle them?

`homework_help` → HomeworkHelperSkill; `generate_notes` → AINotesSkill;
`generate_flashcards` → FlashcardSkill; `test_preparation` → TestPrepSkill;
`create_study_plan` → StudyPlannerSkill; `analyze_progress` →
ProgressAnalysisSkill; `tutor_question`, `document_question`, and
`general_question` → GeneralQuestionSkill fallback.

### 24. How are prompts managed?

Prompt templates are versioned files under `app/prompts/` and composed by the
Prompt Manager with safe parameters. The orchestrator does not build prompts
inline in router code.

### 25. What is MockProvider?

A deterministic provider that returns stable, structured responses without
calling an external model. It is the default so the application and every test
run without an API key. It refuses to invent content that requires a real model,
raising `SkillUnavailableError` with guidance instead.

### 26. What happens when the LLM provider is unavailable?

If the configured provider cannot be built, the harness falls back to
MockProvider and records that in the report. In normal operation, a provider
failure becomes a typed error with a user-safe message; internal provider text
is not leaked. Every response records the provider name.

### 27. How do you prevent tools from accessing another user's data?

The model never supplies a user identifier. The orchestrator injects the
authenticated student's `user_id` into the tool context. Tools and services
filter by that server-side identity, and ownership checks run before any
returned data.

### 28. What happens on invalid or ambiguous input?

Pydantic validates the request; empty or whitespace-only messages return 422.
Ambiguous text classifies to `general_question` and receives a safe fallback
response. Skills that require source material return an actionable message
rather than fabricated content.

---

## D. Database and data

### 29. How many tables are there and what are the main relationships?

Sixteen tables. `users` links to a profile and owns documents, homework
sessions, notes, flashcard sets, quizzes, study plans, progress rows, memories,
and execution logs. Dependent tables (cards, questions, attempts, tasks,
chunks) reference their parents with foreign keys.

### 30. How is spaced repetition implemented?

Each flashcard stores an SRS box and a next-review date. Recording a review
advances the box and schedules the next review. The dashboard uses due cards to
build the daily summary.

### 31. How does quiz grading work?

On submission, the server compares answers with stored correct answers,
computes a score, records the attempt, and returns explanations. The score
feeds progress analytics. Live tests verified a 66.7% example attempt.

### 32. How did you test database integrity?

I ran `PRAGMA foreign_key_check` and orphan-row checks for dependent tables,
and inspected all sixteen tables in the isolated E2E database. Final results:
no foreign-key violations and zero orphan rows.

### 33. How is test data isolated from real user data?

The harness creates a temporary SQLite database per run and deletes it
afterwards. Live QA used dedicated files (`step11_e2e.db`, `step11_ui.db`). The
developer database is not used for destructive tests.

---

## E. Memory and personalisation

### 34. How does the memory system work?

Memories are stored per user with category, content, importance, and a
last-used timestamp. When personalization is enabled, the service selects relevant
memories (lexical overlap, recency, importance) and injects them into the
prompt. The response metadata reports whether a memory was used.

### 35. How do you ensure memory privacy?

Only memories owned by the authenticated user are considered. The API rejects
secret-like content and instruction-override attempts. Live tests confirmed
that another user cannot read, edit, or delete memories.

### 36. Can a user turn personalisation off?

Yes. The toggle is stored on the user's profile. When disabled, no memories are
injected and the response reports `memories_used = 0`. Both states were tested
end to end.

### 37. Why lexical retrieval instead of embeddings?

Embeddings require an additional model and index, which was outside the
project scope and the available provider configuration. Lexical retrieval is
deterministic and testable. Embedding-based retrieval is explicitly listed as
future work.

---

## F. Harness and testing

### 38. What is Harness Engineering?

A subsystem that automatically evaluates the real application components:
routing, skills, tools, memory, security, output structure, and regressions. It
runs against an isolated database, produces JSON and Markdown reports with
unique run IDs, and preserves previous runs.

### 39. How do you evaluate AI responses?

Structurally and behaviourally: correct intent and skill selection, valid
response schema, required fields, persistence side effects, user isolation,
error handling, and security boundaries. The harness does **not** judge
factual accuracy; that requires human or LLM-judge evaluation and is documented
as a limitation.

### 40. What are the harness results?

Sixty scenarios: 59 passed, 0 failed, 1 skipped. The skip is web search, which
has no configured provider. The pass rate over executed scenarios is 100%, and
the average scenario duration was 306.1 ms in the final run. Skipped scenarios
are excluded from the denominator.

### 41. How do you test the backend?

With 206 pytest tests covering health, auth, documents, CRUD, agent, skills,
tools, memory, and harness. Cross-user isolation, upload validation, and
security boundaries are tested. Live HTTP scripts add 95 end-to-end checks
against a running server.

### 42. How do you test the frontend?

With 39 Vitest and React Testing Library tests covering the app shell,
authentication, navigation to every page, mobile drawer, dashboard states,
assistant flow, documents, flashcards, quizzes, harness, API errors, and service
contracts. The production build is also verified.

### 43. How did you test the complete system?

Through workflow-based E2E scripts, a system probe, database integrity checks,
and a live browser session that registered an account, opened all nine pages,
and ran the harness from the UI.

### 44. What defect did testing find?

A tool error handler replaced an actionable `SkillUnavailableError` message with
the exception class name. I fixed it and added a regression test. My first fix
was too broad and leaked provider text; the existing suite caught that, so I
narrowed the fix. Both are documented in the bug-fix log.

### 45. How do you ensure reports contain no secrets?

Reports are built from redacted run data (IDs, counts, timings, statuses). A QA
check scans the Markdown report for passwords, bearer tokens, and token fields.
Harness execution is administrator-only, and anonymous access returns 401.

---

## G. Security, limitations and future work

### 46. How is user data protected?

bcrypt password hashing, JWT validation, server-side ownership checks, per-user
file directories, typed input validation, restricted CORS, safe error messages,
and memory privacy rules. Cross-user access was tested on every resource
family.

### 47. What about SQL injection and XSS?

All database access is parameterised through SQLAlchemy. Injection strings in
login and search were rejected or treated as literal text. The frontend has no
`dangerouslySetInnerHTML` or `innerHTML`; agent markdown renders as escaped
React text.

### 48. Is CSRF a risk?

Classic CSRF is not applicable because authentication uses a Bearer header, not
cookies or ambient credentials. The residual risk is that a token in
`localStorage` is readable if XSS occurs, which is why escaping is enforced.

### 49. What are the main limitations?

No real LLM quality evaluation (mock provider default); rule-based intent
classification; harness checks are structural, not factual; web search
unavailable without configuration; metadata-only document search and no OCR;
lexical memory retrieval; harness reads open to authenticated users (no private
data); responsive checks via component tests rather than devices; no rate
limiting or security headers; conversation turns not persisted.

### 50. What would you improve in the future?

Integrate a real LLM and add quality evaluation; add embedding retrieval and
OCR; persist multi-turn conversations; add rate limiting, account lockout, and
security headers; restrict harness reads to administrators; add route-level
code splitting; and run usability tests on real devices.

### 51. Why should this project receive a good grade?

Because it is a complete, working, tested system rather than a prototype. It
demonstrates requirements analysis, layered architecture, a modular agent,
security enforcement, a novel evaluation harness, honest reporting of
limitations, and a coherent set of deliverables that a student can actually
use.

### 52. What did you learn from the project?

That AI features are engineering problems, not just prompt problems: routing,
validation, isolation, persistence, and evaluation matter more than the model
call. I also learned that honest failure handling and regression tests are
essential when fixing defects under time pressure.
