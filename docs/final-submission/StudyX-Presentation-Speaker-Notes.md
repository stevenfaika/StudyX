# StudyX Presentation Speaker Notes (Bilingual)

**Deck:** `StudyX-Final-Presentation.pptx` (18 slides)  
**Language:** English speaking text with Chinese cues  
**Target duration:** ≈ 12 分钟  
**Prepared:** 6 December 2026

## How to use these notes

- The **[EN]** block is the speaking text. Say it in your own words; do not read the slides verbatim.
- The **[中文提示]** block explains the intent, the key facts, and what to emphasise.
- The **[过渡]** line is the bridge to the next slide. Pause briefly before advancing.
- Numbers are the final verified results: 206 backend tests, 39 frontend tests, 95 live checks,
  60 harness scenarios (59 passed, 1 skipped). Do not round or invent additional figures.
- Replace `[Student Name]` before rehearsing. Timing is a guide, not a strict limit.

## Timing overview

| Slides | Section | Time |
|---|---|---|
| 1–4 | Opening, agenda, problem | ≈ 2:35 |
| 5–6 | Objectives and solution | ≈ 1:10 |
| 7–9 | Architecture, stack, database | ≈ 2:05 |
| 10–13 | Agent, skills, tools, memory | ≈ 2:55 |
| 14–15 | Frontend and harness | ≈ 1:25 |
| 16–18 | Testing, challenges, conclusion | ≈ 2:10 |

---

## Slide 1 — Title (≈ 40 秒)

**English (speak):**

Good morning. My name is [Student Name], and this is StudyX, my final-year project: an AI-powered study partner for homework help, AI notes, flashcards, and test preparation. StudyX is not a single chatbot. It is a complete study workspace where a student can ask questions, generate revision material, practise tests, plan their week, track progress, and manage their own documents — all in one authenticated account. The screenshot on the right is the real dashboard, captured during final testing.

**中文提示：**

问好并报出姓名与项目全称。用一句话点明定位：“不是聊天机器人，而是一体化学习工作区”。强调八个模块、同一账号、数据隔离。手指右侧真实截图，说明它来自最终测试，不是设计稿。

**过渡：** I will start with why this project exists.

---

## Slide 2 — Agenda (≈ 25 秒)

**English (speak):**

I will follow the project lifecycle. First, the problem and objectives. Then the architecture and the AI agent design. After that, implementation details: skills, tools, memory, and the evaluation harness. I will show the working frontend, present the actual test results and limitations, and finish with challenges and future work.

**中文提示：**

按“问题 → 目标 → 设计 → 实现 → 测试 → 展望”的顺序介绍，让评委对结构有预期。不要逐条念目录，每个部分用一句话带过即可。

**过渡：** Let me begin with the problem.

---

## Slide 3 — Introduction (≈ 45 秒)

**English (speak):**

University study is made of many small tasks: reading, solving problems, summarising, memorising, practising, and deciding what to study next. Most students use a different tool for each task, so their materials and progress are fragmented. StudyX brings eight modules into one workspace. The key word is integrated: the same account owns the documents, the notes, the flashcards, the quizzes, and the analytics. Privacy is built in: every record is scoped to the authenticated student. And the project was engineered in documented stages, not assembled as a quick prototype.

**中文提示：**

说明真实痛点：任务多、工具散、数据不连贯。强调三个关键词：一体化、隐私隔离、分阶段工程化。此处只建立背景，不要提前展开每个模块的细节。

**过渡：** So what exactly is the problem?

---

## Slide 4 — Problem Statement (≈ 45 秒)

**English (speak):**

The five problems on the left are the ones I focused on. First, step-by-step help is hard to find; many services give the final answer but not the reasoning. Second, summarising lecture material is repetitive. Third, revision is inefficient because students tend to review what they already know. Fourth, practice questions are scarce and feedback is delayed. Fifth, progress is invisible until an exam. Each problem maps to a concrete module on the right: structured explanations, generated notes, spaced-repetition flashcards, auto-graded quizzes, and real progress analytics. That mapping became the scope of the project.

**中文提示：**

左手问题、右手模块，逐条对应。重点讲“给答案不给过程”和“复习低效”这两个最普遍的痛点。最后一句点明：问题映射就是项目范围，用这句话自然收住范围，避免评委追问“为什么不做别的”。

**过渡：** These problems led to the objectives.

---

## Slide 5 — Project Objectives (≈ 35 秒)

**English (speak):**

I defined eleven objectives; the six headline goals are shown here. Each one was implemented and verified in the final testing stage. The sixth goal is the engineering differentiator: not just 'use an AI model', but build a modular agent with skills, tools, memory, and an automated harness that evaluates the real behaviour of the system.

**中文提示：**

说明共 11 项目标，这里展示 6 项核心目标，均已实现并在最终测试中验证。重点强调第 6 项是工程亮点：可扩展 Agent + 可复现评测，而不是“套一个模型”。

**过渡：** Here is the proposed solution.

---

## Slide 6 — Proposed Solution (≈ 35 秒)

**English (speak):**

The solution has eight student-facing modules on top of shared foundations: JWT authentication, per-user isolation, SQLite persistence, a memory service, and the harness. On the right is the real dashboard. The study summary, weekly completion, and quick actions are driven by backend data. Nothing on this page is hard-coded sample content.

**中文提示：**

先讲“八模块 + 五个共享基础”，再指右侧截图。强调页面数据来自后端，不是写死的样例，以此回应评委常见的“这是不是 demo 假数据”疑问。

**过渡：** The next question is how the system is structured.

---

## Slide 7 — System Architecture (≈ 55 秒)

**English (speak):**

The architecture has six layers. The frontend is React, TypeScript, and Tailwind. The API layer uses FastAPI and Pydantic for validation. Business services enforce ownership and document processing. The AI agent layer holds the orchestrator, six skills, nine tools, and memory. The data layer is async SQLAlchemy over SQLite with sixteen tables. Finally, the provider boundary lets the agent run against a deterministic mock or an OpenAI-compatible model. I chose a monolith deliberately: it is easy to deploy for a course project, but the internal boundaries keep the agent independently testable. Requests are validated and authorised before any agent or database work begins.

**中文提示：**

自上而下讲六层，每层一句。解释“为什么用单体”：课程项目易部署，但内部分层保证 Agent 可独立测试。补一句关键顺序：鉴权与校验发生在进入 Agent 和数据库之前。

**过渡：** This design is implemented with the following stack.

---

## Slide 8 — Technology Stack (≈ 30 秒)

**English (speak):**

The stack was chosen for clarity, typing, and testability. React and TypeScript catch integration mistakes at compile time. FastAPI and Pydantic give typed API contracts and automatic documentation. Async SQLAlchemy keeps database access non-blocking. Vitest and pytest provide the automated evidence I will show later. The same stack was used in the final verified run.

**中文提示：**

不要逐项念技术名，讲选择理由：类型安全、非阻塞、可测试。最后一句强调：最终验证使用的就是这套技术栈，避免“文档与实现不一致”的质疑。

**过渡：** The data layer deserves a closer look.

---

## Slide 9 — Database Design (≈ 40 秒)

**English (speak):**

The database has sixteen tables. The diagram groups them by purpose: documents, study artifacts, revision, assessment, planning, and agent data. Every user-owned row carries a user identifier, and services check ownership before returning or modifying data. In final testing I ran the foreign-key check and orphan-row checks. There were no violations, and cross-user access tests returned 403 or 404 across every resource family.

**中文提示：**

按用途分组讲 16 张表，不逐表念。强调两点：每行都有 user_id；所有权在 service 层校验而非只靠前端。给出实测结论：外键无违规、无孤儿行、跨用户访问返回 403/404。

**过渡：** At the centre of the system is the AI agent.

---

## Slide 10 — AI Agent Architecture (≈ 60 秒)

**English (speak):**

This is the core of the project. Every chat request follows nine steps: validate the request, classify the intent, select a skill, retrieve relevant memories, compose a prompt, execute the skill and its tools, validate the output, return the response with metadata, and log the execution. Two design decisions matter. First, the skill registry is open/closed: new skills can be added without editing the orchestrator. Second, tools never receive a user identifier from the model. The orchestrator injects the authenticated student context, so a prompt cannot request another student's data. The provider boundary means the same orchestration runs with the mock provider during testing and with a real model in deployment.

**中文提示：**

本页是重点，放慢语速。按九步走一遍即可，不要展开每个内部函数。重点解释两个设计决策：开闭式技能注册、用户身份由服务端注入。最后说明 Provider 边界让测试与部署共用同一套编排逻辑。

**过渡：** The six skills are the workflows inside this pipeline.

---

## Slide 11 — Six Custom AI Skills (≈ 40 秒)

**English (speak):**

A skill is a complete workflow, not a prompt. HomeworkHelper produces a step-by-step explanation and saves the session. AINotes generates structured notes from supplied material. FlashcardSkill creates cards with spaced-repetition boxes. TestPrep generates, grades, and explains quizzes. StudyPlanner creates daily tasks. ProgressAnalysis aggregates mastery and weak topics. Tutor, document, and general questions deliberately share a fallback skill. That mapping is verified by the harness rather than left implicit.

**中文提示：**

先给定义：“Skill 是完整工作流，不是一段提示词”。六个技能各一句，不展开细节。主动说明 tutor/document/general 共用兜底技能，并强调该映射已被 Harness 验证，体现“设计选择是可测试的”。

**过渡：** Skills call tools to perform concrete actions.

---

## Slide 12 — Nine Integrated Tools (≈ 40 秒)

**English (speak):**

Tools isolate side effects: reading PDFs, searching a student's document chunks, safe calculation, flashcards, quiz generation, plan persistence, progress queries, and file management. Web search deserves a specific note. It requires a provider and an API key. In the verified configuration it is not available, so the tool reports that honestly, and the harness records the scenario as skipped rather than passed. I do not claim a capability that was not exercised.

**中文提示：**

强调 Tool 的边界：单一能力、输入 schema、超时、类型化错误。重点讲 Web Search 的诚实处理：未配置就明确报告不可用，Harness 记为 skipped 而不是 passed。这句话能直接回应“有没有造假”的质疑。

**过渡：** Tools and skills are made personal through memory.

---

## Slide 13 — Memory and Personalization (≈ 40 秒)

**English (speak):**

Personalization is opt-in. When it is enabled, StudyX selects relevant memories owned by that student, injects them into the prompt, and reports that a memory was used. When it is disabled, nothing is injected and the report is zero. The API rejects secret-like memory content and instruction-override attempts. Live tests verified both personalization states and confirmed that another student cannot read, edit, or delete these memories. Retrieval is lexical, not embedding-based. That is a documented limitation and a clear next step.

**中文提示：**

关键词：opt-in、只取本人记忆、响应中报告 memories_used。给出实测：开启为 1、关闭为 0；跨用户不可读写。主动承认检索是词法匹配而非向量检索，并说明这是已记录的局限与下一步工作。

**过渡：** Here is the interface students actually use.

---

## Slide 14 — Frontend Demonstration (≈ 30 秒)

**English (speak):**

These are real screens, not mockups. The dashboard, notes, and flashcards pages are shown. During the browser smoke test I registered an account, opened all nine main pages, and confirmed that each page rendered its heading and its empty or loaded state without errors. The interface also handles loading, error, and empty states, which matters for a demo where a new account starts with no data.

**中文提示：**

强调“真实截图、不是设计稿”。说明浏览器冒烟测试：注册账号、打开九个主页面，标题与空状态均正常。补一句：加载、错误、空状态都有处理，新账号演示不会白屏。

**过渡：** But how do we know the agent behaves correctly?

---

## Slide 15 — Harness Engineering (≈ 55 秒)

**English (speak):**

The harness is what turns 'the agent seems to work' into evidence. It runs the real orchestrator, skills, tools, and memory services against an isolated temporary database. It never reads student data. The final full run contained sixty scenarios: fifty-nine passed, zero failed, and one skipped. The skip is web search, because no provider is configured. Skipped scenarios are excluded from the pass-rate denominator, not counted as passes. Execution is restricted to administrators, reports are timestamped, and previous reports are preserved. The screenshot shows a routing run with ten out of ten passed, executed from the dashboard.

**中文提示：**

解释 Harness 的价值：把“看起来能用”变成证据。说明隔离数据库、不读学生数据、60/59/0/1、skip 不计入分母。补充管理员权限与报告留存，并指截图中的 10/10 路由测试。

**过渡：** The complete verification results are on the next slide.

---

## Slide 16 — Testing and Evaluation (≈ 50 秒)

**English (speak):**

These are the final executed results. The backend suite passes 206 tests. The frontend passes 39 component and integration tests. The live HTTP checks total 95 across three scripts, and the harness runs 60 scenarios. The database check found sixteen tables with clean foreign keys and no orphan rows. The production build succeeds; the only warning is an advisory about the bundle size. Testing also found a real defect: a tool error handler replaced an actionable message with an exception class name. I fixed it and added a regression test. The first attempt at that fix leaked provider text, and the existing suite caught it — so I narrowed the fix. I mention this because the value of testing is exactly this: it catches your own mistakes.

**中文提示：**

报数字要平稳：206 / 39 / 95 / 60，不要一口气念完。点出构建仅有体积提示。用 BUG 案例说明测试价值：先修复、再加回归；第一次修复泄漏 provider 文本，被现有用例拦下，随后收窄修复。这个故事能体现真实的工程过程。

**过渡：** Of course, the project also had constraints.

---

## Slide 17 — Challenges and Solutions (≈ 45 秒)

**English (speak):**

The main challenge was the absence of a paid model key. Instead of faking output, I built a deterministic provider and a provider boundary, so every test remains runnable and a real model can be added later. The other challenges were cross-user security, non-deterministic AI output, and preventing provider errors from leaking internal text. Each has a concrete solution shown here. Future work follows directly from the documented limitations: a real LLM with quality evaluation, embedding-based retrieval, OCR, multi-turn conversations, rate limiting and security headers, code splitting, admin-only harness reads, and real device testing.

**中文提示：**

按“挑战—解决方案”讲四点：无付费 Key、跨用户安全、输出不确定、错误信息泄漏。未来工作要与局限一一对应，不要空泛罗列；最后点一句“这些都是已文档化的下一步”。

**过渡：** Let me conclude.

---

## Slide 18 — Conclusion (≈ 35 秒)

**English (speak):**

In conclusion, StudyX is an integrated, modular, and tested study partner. Eight modules share one authenticated workspace. Nine intents route to six skills and nine tools through a single orchestrator. The system is verified by 206 backend tests, 39 frontend tests, and 95 live checks. And it is honest: one scenario is skipped for a real reason, and the limitations are documented. The project is ready for a live demonstration. Thank you for your attention — I am happy to take questions.

**中文提示：**

收束三点：一体化、模块化、可验证。再次报核心数字。强调“诚实”：skip 有理由、局限有文档。致谢后停顿，保持视线看向评委，不要急着点下一页或收电脑。

---

## Delivery reminders

1. Keep the nine-step pipeline explanation (Slide 10) as the technical centre of the talk.
2. Never claim a real-LLM quality result: the verified configuration uses the deterministic provider.
3. Treat the skipped web-search scenario as evidence of honesty, not as a weakness.
4. If time is short, compress Slides 2, 8 and 11; never skip Slides 10, 15 or 16.
5. For the live demo that follows, use `StudyX-Live-Demo-Guide.md`.
