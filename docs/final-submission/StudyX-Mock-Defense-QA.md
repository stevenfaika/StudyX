# StudyX Mock Defense Q&A — Simulated Panel Session

**Purpose:** A rehearsable simulation of the question-and-answer period after the
18-slide defense presentation.
**Deck:** `StudyX-Final-Presentation.pptx`
**Companion files:** `StudyX-Defense-Questions.md` (52-question bank),
`StudyX-Presentation-Speaker-Notes.md` (slide notes), `StudyX-Live-Demo-Guide.md`.
**Simulated duration:** 30–35 minutes for 26 questions, including selective
follow-ups.
**Language:** English reference answers with Chinese cues.

> Every answer below matches the actual implementation. Numbers are the final
> verified results of 6 December 2026. Where something is not implemented, the
> answer says so instead of inventing a capability.

---

## 1. Panel setup

| Role | Background | What they tend to ask |
|---|---|---|
| **Examiner A — Chair (Software Engineering)** | Process, requirements, project management | Motivation, scope, requirements, testing discipline, what you personally did |
| **Examiner B — Systems and Security** | Architecture, backend, databases | Layering, technology choices, authorization, data isolation, scalability |
| **Examiner C — AI and Evaluation** | Agents, LLMs, evaluation | Orchestrator, skills vs tools, memory, MockProvider, harness, limitations |

The chair controls time, opens the session, and usually asks the closing
question. Examiner B and C interrupt with follow-ups.

---

## 2. Session flow (≈ 32 minutes)

| Time | Segment | Questions | Focus |
|---|---|---|---|
| 0:00–0:30 | Opening statement | — | One-sentence positioning |
| 0:30–5:00 | Round 1 — Opening | Q1–Q4 | Motivation, problem, scope, NFRs |
| 5:00–12:00 | Round 2 — Architecture | Q5–Q10 | Layers, stack, auth, isolation, database |
| 12:00–20:00 | Round 3 — AI Agent | Q11–Q17 | Pipeline, classifier, skills/tools, memory, provider |
| 20:00–24:30 | Round 4 — Evidence | Q18–Q21 | Harness, results, the skipped scenario, limitations |
| 24:30–32:00 | Round 5 — Curveballs | Q22–Q26 | Frameworks, correctness, scale, lessons, grade |

**Answer length:** 45–75 seconds for the main answer, 20–30 seconds for a
follow-up. Not every question needs a follow-up; the chair will select them.
If you exceed 90 seconds, the chair will interrupt — practise with a timer.

---

## 3. Ground rules for the simulation

1. **Answer the question that was asked.** Do not restart the presentation.
2. **Lead with the conclusion**, then give one or two supporting facts.
3. **One number per answer** is enough. Never invent a statistic.
4. **Use the honest boundary**: "That is not implemented; it is documented as
   future work because…" This is a strength, not a weakness.
5. **If you do not know**, say so and explain how you would find out. Do not
   improvise a technical claim.
6. **Keep a glass of water nearby.** A two-second pause before answering looks
   composed, not unprepared.

### Opening statement (30 seconds, memorise the shape)

> "StudyX is an AI-powered study partner that integrates eight study modules in
> one authenticated workspace. The technical contribution is a controlled agent
> pipeline with six custom skills, a general fallback, nine tools, opt-in
> memory, and an evaluation harness that tests the real components. The system
> is verified by 206 backend tests, 39 frontend tests, 95 live checks, and 60
> harness scenarios. I am happy to take questions on any part of the design or
> the evidence."

---

## 4. Round 1 — Opening questions (Q1–Q4)

### Q1. "In one minute, what is StudyX and why did you build it?"

**中文意图：** 送分题，考表达的清晰度。30 秒内说清“是什么、给谁、为什么”。

**Reference answer (EN):**

> StudyX is an AI-powered study partner for university students. It combines
> homework explanations, open-ended tutoring, note generation, flashcards,
> practice tests, study planning, progress analysis, and document management
> in one authenticated workspace. I chose it because it addresses problems I
> experience as a student, and it exercises the full engineering lifecycle —
> requirements, architecture, security, testing, and documentation — rather
> than being a single model call.

**Likely follow-up:** "How is it different from ChatGPT?"

> ChatGPT is a general assistant that does not own your documents, quiz history,
> or study plan. StudyX keeps those artifacts connected to one account, enforces
> ownership on the server, and routes each request to a dedicated workflow
> and, when that workflow produces a study artifact, persists it — a note, a
> flashcard set, a graded attempt, or a plan.

**Scoring cues:** clear definition; real motivation; a concrete differentiator.

---

### Q2. "What problem does it solve, and who is it for?"

**中文意图：** 考问题定义是否具体，避免“帮助学习”这种空话。

**Reference answer (EN):**

> The problem is fragmentation. Students use one tool to ask questions, another
> to summarize, another for flashcards, and a spreadsheet for planning, so
> material and progress do not connect. StudyX targets individual university
> students, especially those preparing independently for exams; a secondary user
> is a part-time student with limited study time. The system gives them one
> workspace and feedback based on their own attempts.

**Likely follow-up:** "Why not build a teacher dashboard?"

> Teacher dashboards and classroom management are a different product with
> different privacy and authorization requirements. I kept the scope to the
> individual student so the data model and security model stay coherent.
> Multi-user classrooms are listed as future work, not claimed as implemented.

**Scoring cues:** specific users; specific pain; scope discipline.

---

### Q3. "What is in scope, and what did you deliberately exclude?"

**中文意图：** 考官在确认你是否知道边界。主动列出排除项会加分。

**Reference answer (EN):**

> Included: eight student modules, JWT authentication, per-user isolation, six
> custom skills plus a general fallback, nine tools, opt-in memory, and the
> evaluation harness. Excluded:
> teacher dashboards, native mobile apps, OCR for scanned PDFs,
> embedding-based search, multi-turn conversation persistence, and production
> operations features such as rate limiting and security headers. The exclusions
> are documented, not hidden.

**Likely follow-up:** "Why exclude OCR?"

> It requires an additional OCR dependency and a different extraction pipeline.
> When text is extracted, a PDF with no extractable text is reported clearly,
> so the limitation is visible rather than producing empty notes.

**Scoring cues:** explicit boundary; reason for each exclusion; no overclaiming.

---

### Q4. "What were the most important non-functional requirements?"

**中文意图：** 借 NFR 引出后面的测试与 Harness，形成叙事闭环。

**Reference answer (EN):**

> Security first: bcrypt, JWT, and server-side ownership checks. Performance:
> local reads in tens of milliseconds in the measured environment. Usability:
> loading, error, and empty states on every page. Maintainability: a layered
> architecture and typed contracts. Testability: a provider boundary and
> isolated databases, which is what made 206 backend tests and a 60-scenario
> harness possible.

**Likely follow-up:** "Which NFR was hardest to satisfy?"

> Testability. AI output is non-deterministic, so I introduced a deterministic
> provider and a temporary database per harness run. Without that, repeatable
> evaluation would not be possible.

**Scoring cues:** prioritization; measurable wording; link to evidence.

---

## 5. Round 2 — Architecture and security (Q5–Q10)

### Q5. "Walk us through the architecture."

**中文意图：** 用六层结构回答，强调职责与依赖方向。

**Reference answer (EN):**

> Six layers: a React, TypeScript, and Tailwind frontend; a FastAPI and Pydantic
> API; business services that enforce ownership and document handling; the AI
> agent layer with the orchestrator, six custom skills, a general fallback, nine
> tools, and memory; async SQLAlchemy over SQLite with sixteen tables; and a
> provider boundary for mock or OpenAI-compatible models. Dependencies point
> downward, and authorization is enforced before any agent or domain-resource
> access.

**Likely follow-up:** "Where does business logic live?"

> In services and repositories, not in routers and not in the frontend. Routers
> validate and delegate; services enforce ownership and orchestrate persistence.

**Scoring cues:** six layers in order; one responsibility each; no hand-waving.

---

### Q6. "Why a monolith rather than microservices?"

**中文意图：** 考技术判断，不是技术潮流。强调“当前规模合适”。

**Reference answer (EN):**

> A monolith keeps deployment and debugging simple for a one-developer course
> project. Internally it is layered, so the agent can be tested without HTTP and
> the provider can be replaced without touching orchestration. Microservices
> would add network failure modes, service discovery, and deployment overhead
> without a demonstrated benefit at this scale.

**Likely follow-up:** "Would you change it for production?"

> I would keep the modular boundaries but split out agent execution and document
> processing first, because those have different scaling and failure profiles.

**Scoring cues:** context-sensitive decision; acknowledges trade-off; no dogma.

---

### Q7. "Why React, FastAPI, and SQLite?"

**中文意图：** 每个选择都要有理由，并且知道生产环境如何替换。

**Reference answer (EN):**

> React and TypeScript catch integration errors at compile time and cover
> routing, charts, and forms through a mature ecosystem. FastAPI and Pydantic
> give typed contracts, dependency injection, async handling, and automatic
> OpenAPI documentation. SQLite makes the project self-contained and lets each
> test run use an isolated file. Async SQLAlchemy keeps database calls
> non-blocking and parameterizes queries.

**Likely follow-up:** "Why not PostgreSQL?"

> PostgreSQL is the right choice for concurrent production use. For a
> single-user demonstration, SQLite removes server setup and credentials; the
> data layer is isolated behind SQLAlchemy, so a migration is feasible.

**Scoring cues:** reasons tied to project context; production alternative named.

---

### Q8. "How are authentication and authorization implemented?"

**中文意图：** 区分“认证”和“授权”，并主动说明 token 存储的残余风险。

**Reference answer (EN):**

> Passwords are hashed with bcrypt at cost 12. Login issues a JWT signed with
> HS256 and a 60-minute expiry. A FastAPI dependency validates the token and
> resolves the current user; protected routes reject missing, malformed, or
> expired tokens with 401. Tokens are sent in the Authorization header, not
> cookies. Authorization is separate: every top-level user-owned table has a
> user_id, child rows are scoped through their parent or their own user_id, and
> services check ownership before reading, updating, or deleting.

**Likely follow-up:** "Where is the token stored on the client?"

> In localStorage. That is convenient but readable if XSS occurs, which is why
> the frontend never uses dangerouslySetInnerHTML and renders agent markdown as
> escaped React text. An httpOnly cookie session is a documented improvement.

**Scoring cues:** correct status codes; server-side authority; residual risk stated.

---

### Q9. "How do you prevent one student from reading another student's data?"

**中文意图：** 这是安全核心题。答案必须是“服务端注入身份”，不是“前端隐藏”。

**Reference answer (EN):**

> The model never supplies a user identifier. The orchestrator injects the
> authenticated student's user_id into every tool and service call. Queries
> filter by that server-side identity, and ownership checks run before data is
> returned. A prompt cannot request another student's records because the model
> has no parameter for it. Cross-user tests return 403 or 404 across every
> resource family, and the harness repeats those checks.

**Likely follow-up:** "Why 404 instead of 403 sometimes?"

> For some resources a 404 avoids confirming that another user's record exists.
> Both are denials; the choice is deliberate and tested.

**Scoring cues:** server-side identity; no model-supplied IDs; tested evidence.

---

### Q10. "How did you design the database, and how did you verify it?"

**中文意图：** 16 张表按域分组，不逐表背诵；用完整性检查收尾。

**Reference answer (EN):**

> Sixteen tables. A user owns a profile, documents and chunks, homework
> sessions, notes, flashcard sets and cards, quizzes, questions and attempts,
> study plans and tasks, progress rows, memories, and execution logs. Dependent
> rows use foreign keys and cascade where appropriate. Final checks found no
> foreign-key violations and zero orphan rows.

**Likely follow-up:** "How do you handle schema changes?"

> Startup creates missing tables and runs an idempotent migration for the memory
> columns. For a larger system I would adopt Alembic with versioned migrations.

**Scoring cues:** grouping by domain; ownership column; integrity evidence.

---

## 6. Round 3 — AI agent (Q11–Q17)

### Q11. "What is an AI agent in this project, and why this design?"

**中文意图：** 最重要的一题。强调“受控流水线”，并解释为什么不做自主循环。

**Reference answer (EN):**

> In this project an agent is a controlled request pipeline, not an autonomous
> loop. It validates the request, classifies intent, selects a skill, retrieves
> memories, composes a prompt, executes the skill and tools, validates output,
> returns metadata, and logs the run. I chose this because it is deterministic
> enough to test, bounded enough to secure, and explicit enough to explain.

**Likely follow-up:** "Why not an autonomous agent?"

> Autonomy would add uncontrolled tool loops and make evaluation and cost
> unpredictable. The study tasks are well-defined workflows, so routing to a
> skill is the right level of agency.

**Scoring cues:** definition; three reasons; contrast with autonomy.

---

### Q12. "Walk through the nine steps of the orchestrator."

**中文意图：** 必须背熟。按顺序说，不插入实现细节。

**Reference answer (EN):**

> Nine steps. Validate the request; classify it into one of nine intents; select
> the skill; retrieve memories only if personalization is on; compose a versioned
> prompt; execute the skill, with tools going through the registry for validation,
> timeout, and server-injected user context; validate the output; return the
> response with intent, skill, and provider; and write an execution log.

**Target length:** ≈ 35 seconds (strictly under 50).

**Likely follow-up:** "What is logged?"

> The user ID, intent, selected skill, provider, status, duration, model and prompt
> version, plus the error message. A response that fails validation is stored as
> an error with the reason. Two boundaries: the request ID is returned to the
> client for tracing but not stored, and input that fails schema validation returns
> 422 before logging. No token or password is ever logged.

**Scoring cues:** correct order; memory conditional; logging fields and privacy boundary.

---

### Q13. "How does intent classification work, and why not let the LLM do it?"

**中文意图：** 展示取舍：确定性、延迟、测试成本。

**Reference answer (EN):**

> It is rule-based keyword and pattern matching returning one of nine intents
> with a confidence score. It is deterministic, fast, and testable without a
> paid model. All nine intents and the empty-message fallback were tested. The
> limitation is that unusual phrasing may fall back to general_question; an LLM
> classifier could replace it behind the same interface.

**Likely follow-up:** "What happens to an ambiguous question?"

> It falls back to GeneralQuestionSkill and returns a safe general response with
> a warning, rather than guessing a specialized workflow and persisting the
> wrong artifact.

**Scoring cues:** mechanism; trade-off; fallback behavior.

---

### Q14. "What is the difference between a skill and a tool?"

**中文意图：** 用具体例子回答，避免抽象定义。

**Reference answer (EN):**

> A skill owns a workflow and its user-facing result. A tool performs one atomic
> operation. For example, TestPrepSkill generates a quiz, grades it, records the
> attempt, and updates progress; quiz_generator generates and stores the
> questions. Skills orchestrate the workflow and own the result; tools execute
> narrow operations and are reusable across skills.

**Likely follow-up:** "Can a tool be called without a skill?"

> In the normal product path, skills call tools through the orchestrator so user
> context and logging are injected. Tools are also unit-tested directly with an
> explicit user context.

**Scoring cues:** clear distinction; one concrete pair; reuse rationale.

---

### Q15. "How does memory and personalization work, and how is privacy protected?"

**中文意图：** 关键词：opt-in、只取本人记忆、memories_used。

**Reference answer (EN):**

> Memories are stored per user with category, content, importance, and a
> last-used timestamp. When personalization is enabled, the service retrieves
> relevant memories by lexical overlap, recency, and importance, injects them
> into the prompt, and reports memories_used. When disabled, nothing is
> injected and the count is zero. The API rejects secret-like content and
> instruction-override attempts, and cross-user tests confirm isolation.

**Likely follow-up:** "Why lexical retrieval instead of embeddings?"

> Embeddings require an additional model and index outside the available
> configuration. Lexical retrieval is deterministic and testable; embedding
> retrieval is listed as future work.

**Scoring cues:** both states tested; injection boundary; limitation acknowledged.

---

### Q16. "What is MockProvider, and what happens when a real provider is unavailable?"

**中文意图：** 考“是否造假”。强调回退时明确告知，不编造答案。

**Reference answer (EN):**

> MockProvider is a deterministic provider that returns stable structured
> responses without a network call. It is the default so the application and all
> tests run without an API key. Where content genuinely requires a real model,
> the skill either produces a deterministic fallback with a warning or raises a
> typed SkillUnavailableError with guidance; it never fabricates a solution.
> Every response records which provider was used.

**Likely follow-up:** "If I configure a real key, what changes?"

> Only the provider implementation changes through the environment; the
> orchestrator, skills, tools, memory, and validation stay the same. The
> trade-off is that real-model quality has not been evaluated in this
> submission.

**Likely follow-up:** "How would you configure the backend to use a real LLM provider instead of the mock?"

> It is configuration only. In `backend/.env` I set `LLM_PROVIDER=openai_compatible`,
> `LLM_API_KEY`, `LLM_API_BASE` including the `/v1` suffix, and `LLM_MODEL`, then
> restart the backend because the provider is built once at startup. The provider
> factory validates the key and base URL; the API's safe builder falls back to
> MockProvider with a warning if either is missing, so I check the log and the
> `provider` field in the response. The provider implements the same interface,
> so the orchestrator, skills, tools, memory, and validation are unchanged. Two
> honest boundaries: real-model quality was not evaluated, and the max-token and
> temperature settings are currently fixed per skill rather than read from the
> environment.

**Scoring cues:** determinism; honest fallback; provider boundary; configuration path.

---

### Q17. "How do you stop the model from accessing another user's data?"

**中文意图：** 与 Q9 呼应，但聚焦 Agent 层。答案要短而硬。

**Reference answer (EN):**

> The model never supplies a user identifier. The orchestrator injects the
> authenticated student's user_id into every tool and service call. Queries
> filter by that server-side identity, and ownership checks run before data is
> returned. A prompt cannot request another student's records because the model
> has no parameter for it.

**Likely follow-up:** "What if a tool ignores the context?"

> The orchestrator injects the authenticated user context into the skill layer,
> and skills pass `user_id` into tool payloads; the registry validates that
> input and enforces timeouts. Integration tests and a harness scenario exercise
> cross-user access with two accounts and assert that it is denied.

**Scoring cues:** no model-supplied ID; registry enforcement; tested.

---

## 7. Round 4 — Evidence and limitations (Q18–Q21)

### Q18. "What is Harness Engineering, and what exactly does it evaluate?"

**中文意图：** 说明“真实组件 + 隔离数据库 + 结构/行为验证”，并主动限定范围。

**Reference answer (EN):**

> The harness runs the real orchestrator, skills, tools, and memory services
> against an isolated temporary database. It evaluates routing, skill and tool
> behavior, memory retrieval, persistence, user isolation, error handling,
> output structure, and regressions. It produces timestamped JSON and Markdown
> reports and preserves previous runs. Execution is administrator-only.

**Likely follow-up:** "Does it judge whether the answers are correct?"

> No. It checks structure and behavior, not factual accuracy. Factual quality
> would require human or LLM-judge evaluation, which is documented as a
> limitation rather than implied.

**Scoring cues:** "real components"; scope boundary; report preservation.

---

### Q19. "What are the actual test results?"

**中文意图：** 数字必须准确，语速放慢，一组一组报。

**Reference answer (EN):**

> Final verified results: 206 backend pytest tests pass, 39 frontend Vitest
> tests pass, and 95 live HTTP checks pass across three scripts. The harness
> runs 60 scenarios — 59 passed, 0 failed, 1 skipped. The database has 16 tables
> with clean foreign keys and no orphan rows. The production build succeeds
> with a bundle-size advisory.

**Likely follow-up:** "What is the average harness duration?"

> 306.1 milliseconds per scenario in the final run, run ID
> harness-20261205T163802Z-468.

**Scoring cues:** exact numbers; source run identified; build caveat stated.

---

### Q20. "You skipped one scenario. Isn't that a failure?"

**中文意图：** 这是诚实性得分点。解释 skip 的定义，语气平稳。

**Reference answer (EN):**

> A skip is not a failure. The skipped scenario is web search: no provider or API
> key was configured, so it was not executed. The tool explicitly reports
> unavailability. Skipped scenarios are excluded from the denominator, so the pass
> rate over executed scenarios is 100%. The accurate summary is 59 passed, 0
> failed, 1 skipped.

**Target length:** ≈ 30 seconds.

**Likely follow-up:** "So is it 59 out of 60 or 100 percent?"

> Both, with different denominators: 59 of 60 passed; one skipped; 100% over
> executed.

**Spoken version (memorise):**

> Both, with different denominators: 59 of 60 passed, one was skipped, and 100%
> of executed scenarios passed. I report raw counts, not just the percentage, so
> the skip is visible, and the skip reason is recorded for audit.

**Scoring cues:** precise definitions; no defensiveness; report transparency.

---

### Q21. "What is the biggest limitation?"

**中文意图：** 先承认最大局限，再给可执行的下一步；不要用“时间不够”搪塞。

**Reference answer (EN):**

> The biggest limitation is that the default provider is deterministic, so
> real-LLM answer quality has not been evaluated. The harness validates
> structure, routing, persistence, and security, not factual correctness. The
> next step is to integrate a real provider and add a human or LLM-judge
> evaluation set, while keeping the same harness for behavioral checks.

**Likely follow-up:** "What is the second limitation?"

> Retrieval is lexical for both documents and memory; there is no embedding
> search or OCR. That limits recall on paraphrased or scanned material, and both
> are documented as future work.

**Spoken version (memorise):**

> The biggest limitation is that the default provider is deterministic:
> MockProvider makes no real model call, so actual LLM answer quality has not
> been evaluated. The harness verifies structure, routing, persistence and
> security — not factual correctness. The next step is to configure a real
> provider and add a labelled gold set scored by a human or an LLM judge, while
> keeping the same harness for behavioural checks.

**Scoring cues:** honest ranking; concrete next step; no excuse-making.

---

## 8. Round 5 — Curveball questions (Q22–Q26)

### Q22. "Why didn't you use LangChain or an existing agent framework?"

**中文意图：** 不要贬低框架。说“为了显式展示编排与可测试性”，并承认未做对比实验。

**Reference answer (EN):**

> I did not use LangChain because the project goal was to demonstrate the
> orchestration mechanics explicitly. The pipeline is small: nine steps, two
> registries, and a provider interface. Building it directly keeps behavior
> deterministic and every step testable. A framework could be adopted later, but
> it would add abstraction and dependency without changing what the system does.

**Likely follow-up:** "Did you evaluate a framework?"

> No, I did not run a comparative evaluation. The decision was based on scope
> and testability, and I present it as a design choice, not an empirical result.

**Spoken version (memorise):**

> I did not use LangChain because the goal was to show the orchestration
> explicitly. The pipeline is small — nine steps, two registries, one provider
> interface — so building it directly keeps behaviour deterministic and every
> step testable. A framework would add abstraction and a dependency without
> changing what the system does. I did not run a comparative evaluation; it is a
> design choice, not an empirical claim. A framework could replace the
> orchestration layer later without touching the skills or the API contract.

**Scoring cues:** rationale; no unsupported comparison; openness to adoption.

---

### Q23. "How do you know the AI's answers are correct?"

**中文意图：** 高频陷阱。第一句直接说 “I don't — not in the factual sense.”，再区分行为与内容。

**Reference answer (EN):**

> I don't — not in the factual sense. With the default provider I make no claim
> about factual AI quality. The system verifies routing, schema validity,
> persistence, ownership, and safe failure. For example, the harness confirms the
> right intent selects the right skill, the response has the required fields, rows
> are written for the right user, and cross-user access is denied. Judging factual
> or pedagogical quality would need a labelled gold set and human or calibrated
> judge scoring; that is not implemented and is documented as future work.

**Target length:** ≈ 40 seconds.

**Likely follow-up:** "Then what did you actually verify?"

> Routing, schema validity, persistence for the right user, cross-user denial, and
> safe typed failure.

**Spoken version (memorise):**

> I don't — not in the factual sense. With the default deterministic provider, I
> make no claim about factual or pedagogical correctness. What I can verify is
> behaviour: that each of the nine intents routes to the intended skill, that
> responses contain the required fields, that rows are written for the
> authenticated user, that a second account cannot read the first account's data,
> and that failures are typed and safe rather than leaked stack traces. That is a
> deliberate trade-off: behavioural verification is cheap, repeatable, and runs on
> every change, while factual quality needs a labelled gold set and human or
> calibrated judge scoring, which costs annotation time and was not implemented.
> It is documented as future work, not implied.

**Scoring cues:** refuses to overclaim; distinguishes behavior from content;
lists verified properties.

---

### Q24. "If 10,000 students used this tomorrow, what would break?"

**中文意图：** 考架构判断。明确这是推理，不是实测。

**Reference answer (EN):**

> At 10,000 concurrent students, SQLite and a single process would be the first
> bottlenecks, followed by local file storage and synchronous document
> extraction. I would move to PostgreSQL, add connection pooling and background
> workers, store uploads in object storage, add rate limiting and security
> headers, and separate read models for analytics. This is architectural
> reasoning, not a measured benchmark.

**Likely follow-up:** "What would you measure first?"

> Login latency, document upload and extraction time, and agent request latency
> under concurrency, because those paths are most likely to saturate first.

**Spoken version (memorise):**

> At 10,000 concurrent students, the first bottleneck is SQLite and the
> single-process design: SQLite has one writer, and one process cannot scale
> horizontally. Next is local file storage on a single disk, then synchronous PDF
> extraction, which occupies request workers. My remediation order is: move to
> PostgreSQL with connection pooling; make the API stateless behind a load
> balancer with multiple workers; move extraction and harness runs onto a
> background queue; put uploads in object storage; then add rate limiting,
> security headers, and per-route metrics. I would measure login latency, upload
> and extraction time, and agent latency at p95 under concurrency before choosing
> thresholds. To be clear, this is architectural reasoning, not a measured
> benchmark — I did not run a 10,000-user load test.

**Scoring cues:** identifies the right bottleneck; sequenced remedy; honest about
not having benchmarked.

---

### Q25. "What did you learn, and what would you do differently?"

**中文意图：** 用真实 bug 故事体现工程成长，避免空泛总结。

**Reference answer (EN):**

> The main lesson is that AI features are engineering problems, not just prompt
> problems. Routing, validation, isolation, persistence, and evaluation matter
> more than the model call. I also learned that a fix can introduce a second
> defect: one error-handling fix leaked provider text, and the existing suite
> caught it before release.

**Likely follow-up:** "What would you do differently?"

> I would define the evaluation dataset and the provider interface earlier,
> because both shaped the design late. I would also add rate limiting and
> security headers from the start rather than listing them as future work.

**Spoken version (memorise):**

> The main lesson is that AI features are engineering problems, not just prompt
> problems. Routing, validation, isolation, persistence, and evaluation matter
> more than the model call. I also learned that a fix can introduce a second
> defect: one error-handling change leaked provider text into the response, and
> the existing suite caught it before release. If I did it again, I would define
> the evaluation dataset and the provider interface first, and add rate limiting
> and security headers from day one instead of listing them as future work.

**Scoring cues:** specific lesson; real defect; concrete process change.

---

### Q26. "Why should this project receive a good grade?"

**中文意图：** 收尾题。不卑不亢，用证据说话，并主动指出最弱环节。

**Reference answer (EN):**

> I would ask you to assess it as a complete system: eight modules, a
> modular agent with six custom skills, a general fallback, and nine tools,
> server-side security, 206 backend and 39 frontend tests, 95 live checks, and
> a harness that evaluates the real components. It also documents its
> limitations honestly rather than claiming unverified capabilities.

**Likely follow-up:** "What is the weakest part?"

> Real-model answer quality is unevaluated, and document retrieval is lexical.
> I would fix those before adding new modules.

**Spoken version (memorise):**

> I would ask you to assess it as a complete system: eight student-facing modules,
> a modular agent with six custom skills plus a general fallback, nine tools,
> server-side authorization and isolation, 206 backend tests, 39 frontend tests,
> 95 live HTTP checks, and a 60-scenario harness that runs the real components.
> Just as important, every limitation is documented and every number is
> reproducible from the reports. That combination — a working system, evidence,
> and honest boundaries — is why I believe it merits a strong grade.

**Scoring cues:** evidence-based; no arrogance; self-awareness.

---

## 9. Handling a question you cannot answer

Use this four-step protocol. It buys time and protects credibility.

1. **Clarify:** "Do you mean the routing layer or the provider layer?"
2. **Answer the part you know:** state the verified fact and its evidence.
3. **Mark the boundary:** "That specific measurement was not taken. It is
   documented as future work."
4. **Offer a method:** "I would measure it by…" — one sentence, then stop.

Never fill silence with an invented number or an unverified capability.

---

## 10. Red-line claims — never say these

| Do not say | Say instead |
|---|---|
| "The AI answers are always correct." | "The harness verifies structure, routing, persistence, and security, not factual accuracy." |
| "We passed 60 out of 60." | "59 passed, 1 skipped because web search had no provider; the pass rate over executed scenarios is 100%." |
| "It supports OCR, embeddings, or multi-turn chat." | "Those are documented as future work; retrieval is lexical and conversations are not persisted." |
| "It scales to thousands of users." | "SQLite and a single process suit the course deployment; PostgreSQL and workers would be required at scale." |
| "The harness proves the answers are correct." | "The harness proves behavior, not factual correctness." |
| "I used a real LLM." | "The default provider is deterministic; a real provider can be enabled by configuration." |

---

## 11. Numbers card (memorise)

| Fact | Value |
|---|---|
| Database tables | 16 |
| Intents | 9 |
| Custom skills | 6 + GeneralQuestionSkill fallback |
| Tools | 9 |
| Backend tests | 206 passed |
| Frontend tests | 39 passed in 10 files |
| Live HTTP checks | 95 (40 + 24 + 31) |
| Harness scenarios | 60 total · 59 passed · 0 failed · 1 skipped |
| Harness average | 306.1 ms per scenario |
| Harness run ID | `harness-20261205T163802Z-468` |
| Production bundle | 845.54 kB JS (243.78 kB gzip), 37.92 kB CSS |
| Auth | JWT HS256, 60 minutes, bcrypt cost 12 |

---

## 12. Rehearsal plan

**Session 1 — solo, 30 minutes.** Use a timer and answer aloud. Do not read the
answers; speak from the cue. Record the audio and note every answer over 90
seconds.

**Session 2 — with a friend, 30 minutes.** Give them the panel roles and the
follow-up questions. Ask them to interrupt when an answer lacks a number or a
boundary. Rehearse Q9, Q11, Q17, Q18, Q20 and Q23 twice; they carry the most
weight.

**Session 3 — hostile round, 10 minutes.** Only Q20, Q22, Q23, Q24 and Q26. The
goal is to stay calm and precise when challenged.

**Self-scoring rubric (rehearsal only, not an official mark):**

| Criterion | Weight | What good looks like |
|---|---|---|
| Accuracy | 30% | Every claim matches the implementation; numbers exact |
| Evidence | 25% | Names the test suite, run, or report |
| Structure | 20% | Conclusion first, then one or two facts |
| Honesty | 15% | States boundaries without being prompted |
| Time control | 10% | Main answer under 75 seconds |

---

## 13. Three-minute emergency version

If the panel is short on time, prepare these five answers in this order:

1. **Q1** — what StudyX is and why it exists.
2. **Q11** — the agent is a controlled nine-step pipeline.
3. **Q18** — the harness evaluates real components against an isolated database.
4. **Q19** — 206 / 39 / 95 / 60 (59–0–1).
5. **Q21** — the biggest limitation is unevaluated real-LLM quality.

That sequence covers definition, design, evidence, and honesty in under three
minutes.

---

## 14. One-line closing (after the last question)

> "Thank you. The system is running, the evidence is reproducible, and the
> limitations are documented. I am happy to continue with a live demonstration
> or answer any further questions."

---

## 15. Three-minute compressed drill (final rehearsal)

**Purpose:** A timed final pass over the three highest-risk questions. The answers
for Q12, Q20 and Q23 above are the compressed versions used in this drill.

### 15.1 Timing plan

| Time | Segment | Target |
|---|---|---|
| 0:00–0:35 | Q12 main | 35 s |
| 0:35–0:55 | Q12 follow-up: what is logged | 20 s |
| 0:55–1:25 | Q20 main | 30 s |
| 1:25–1:35 | Q20 follow-up: 59/60 or 100% | 10 s |
| 1:35–2:15 | Q23 main | 40 s |
| 2:15–2:25 | Q23 follow-up: what was verified | 10 s |
| 2:25–3:00 | Buffer and closing line | 35 s |

### 15.2 Final overall review (rehearsal only, not an official mark)

| Criterion | Score | Note |
|---|---|---|
| Accuracy | 29/30 | All three answers match the implementation |
| Evidence | 24/25 | Numbers exact; run ID available |
| Structure | 20/20 | Conclusion first; no detours |
| Honesty | 15/15 | Skip and answer-quality boundaries stated |
| Time control | 9/10 | ≈ 2:30–2:40 total |
| **Total** | **97/100** | Compressed-run estimate |

### 15.3 Three fixed opening sentences

1. Q12: **"Nine steps."**
2. Q20: **"A skip is not a failure."**
3. Q23: **"I don't — not in the factual sense."**

Say each sentence, pause for one second, then continue. The pause signals control.

### 15.4 If time is short

Answer only Q12, Q20 and Q23 in that order. They cover design, evidence and
honesty — the three dimensions the panel is most likely to score.

---

*Prepared 6 December 2026. All figures come from the final verified runs recorded
in `docs/testing/system-test-results.md` and the harness report
`harness-20261205T163802Z-468.md`.*

---

## 16. 主防御速查表 (Master Defense Cheat Sheet)

### 16.1 Four opening lines

Say the line, pause for one second, then continue. The pause signals control.

| # | Opening line | Use it for |
|---|---|---|
| 1 | **"Final verified results."** | Q19 — then report the numbers slowly, group by group |
| 2 | **"A skip is not a failure."** | Q20 — answer before explaining the skip |
| 3 | **"The biggest limitation is…"** | Q21 — no preamble, admit the limitation first |
| 4 | **"I don't — not in the factual sense."** | Q23 — refuse to overclaim before listing what was verified |

> Reserve line for Q12: **"Nine steps."**

### 16.2 Five numbers to memorise

| Number | What it is | Detail to add if asked |
|---|---|---|
| **206** | Backend tests | pytest suite, all pass |
| **39** | Frontend tests | Vitest, 10 files, all pass |
| **95** | Live HTTP checks | 40 + 24 + 31 across three scripts |
| **60** | Harness scenarios | 59 passed, 0 failed, 1 skipped; 100% over executed |
| **16** | Database tables | clean foreign keys, no orphan rows |

### 16.3 30-second elevator pitch (architecture)

> StudyX is a full-stack study platform: React and TypeScript on the front end,
> FastAPI with async SQLAlchemy and SQLite on the back, and JWT authentication.
> The core is a nine-step agent orchestrator: validate the request, classify
> intent, select one of six skills plus a general fallback, recall opt-in memory,
> build a versioned prompt, execute through a validated tool registry, validate
> the response, return provider metadata, and write an execution log. An
> administrator-only harness runs 60 scenarios against an isolated database.
