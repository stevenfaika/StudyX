# StudyX Presentation Script

**Target duration:** 10–15 minutes (about 11 minutes of speaking plus a short live demonstration)
**Slides:** 18
**Note:** Read the slide titles naturally; do not read bullet points verbatim. The
text below is a speaking script, not a transcript to memorise.

---

## Slide 1 — Title (≈ 40 seconds)

Good morning. My name is [Student Name], and this is StudyX, my final-year
project: an AI-powered study partner for homework help, AI notes, flashcards,
and test preparation.

StudyX is not a single chatbot. It is a complete study workspace where a
student can ask questions, generate revision material, practise tests, plan
their week, track progress, and manage their own documents — all in one
authenticated account.

The screenshot on the right is the real application dashboard, captured during
final testing.

---

## Slide 2 — Agenda (≈ 25 seconds)

I will follow the project lifecycle. First, the problem and objectives. Then
the architecture and the AI agent design. After that, the implementation
details: skills, tools, memory, and the evaluation harness. I will show the
working frontend, present the actual test results and limitations, and finish
with challenges and future work.

---

## Slide 3 — Introduction (≈ 45 seconds)

University study is made of many small tasks: reading, solving problems,
summarising, memorising, practising, and deciding what to study next. Most
students use a different tool for each task, so their materials and progress
are fragmented.

StudyX brings eight modules into one workspace. The key word is integrated:
the same account owns the documents, the notes, the flashcards, the quizzes,
and the analytics. Privacy is built in: every record is scoped to the
authenticated student. And the project was engineered in documented stages,
not assembled as a quick prototype.

---

## Slide 4 — Problem Statement (≈ 45 seconds)

The five problems on the left are the ones I focused on. First, step-by-step
help is hard to find; many services give the final answer but not the
reasoning. Second, summarising lecture material is repetitive. Third,
revision is inefficient because students tend to review what they already
know. Fourth, practice questions are scarce and feedback is delayed. Fifth,
progress is invisible until an exam.

Each problem maps to a concrete module on the right: structured explanations,
generated notes, spaced-repetition flashcards, auto-graded quizzes, and real
progress analytics. That mapping became the scope of the project.

---

## Slide 5 — Project Objectives (≈ 35 seconds)

I defined eleven objectives; the six headline goals are shown here. Each one
was implemented and verified in the final testing stage.

The sixth goal is the engineering differentiator: not just "use an AI model",
but build a modular agent with skills, tools, memory, and an automated harness
that evaluates the real behaviour of the system.

---

## Slide 6 — Proposed Solution (≈ 35 seconds)

The solution has eight student-facing modules on top of shared foundations:
JWT authentication, per-user isolation, SQLite persistence, a memory service,
and the harness.

On the right is the real dashboard. The study summary, weekly completion, and
quick actions are driven by backend data. Nothing on this page is hard-coded
sample content.

---

## Slide 7 — System Architecture (≈ 55 seconds)

The architecture has six layers. The frontend is React, TypeScript, and
Tailwind. The API layer uses FastAPI and Pydantic for validation. Business
services enforce ownership and document processing. The AI agent layer holds
the orchestrator, six skills, nine tools, and memory. The data layer is async
SQLAlchemy over SQLite with sixteen tables. Finally, the provider boundary lets
the agent run against a deterministic mock or an OpenAI-compatible model.

I chose a monolith deliberately: it is easy to deploy for a course project,
but the internal boundaries keep the agent independently testable. Requests
are validated and authorised before any agent or database work begins.

---

## Slide 8 — Technology Stack (≈ 30 seconds)

The stack was chosen for clarity, typing, and testability. React and TypeScript
catch integration mistakes at compile time. FastAPI and Pydantic give typed API
contracts and automatic documentation. Async SQLAlchemy keeps database access
non-blocking. Vitest and pytest provide the automated evidence I will show
later.

The same stack was used in the final verified run.

---

## Slide 9 — Database Design (≈ 40 seconds)

The database has sixteen tables. The diagram groups them by purpose: documents,
study artifacts, revision, assessment, planning, and agent data. Every
user-owned row carries a user identifier, and services check ownership before
returning or modifying data.

In final testing I ran the foreign-key check and orphan-row checks. There were
no violations, and cross-user access tests returned 403 or 404 across every
resource family.

---

## Slide 10 — AI Agent Architecture (≈ 60 seconds)

This is the core of the project. Every chat request follows nine steps:
validate the request, classify the intent, select a skill, retrieve relevant
memories, compose a prompt, execute the skill and its tools, validate the
output, return the response with metadata, and log the execution.

Two design decisions matter. First, the skill registry is open/closed: new
skills can be added without editing the orchestrator. Second, tools never
receive a user identifier from the model. The orchestrator injects the
authenticated student context, so a prompt cannot request another student's
data.

The provider boundary means the same orchestration runs with the mock provider
during testing and with a real model in deployment.

---

## Slide 11 — Six Custom AI Skills (≈ 40 seconds)

A skill is a complete workflow, not a prompt. HomeworkHelper produces a
step-by-step explanation and saves the session. AINotes generates structured
notes from supplied material. FlashcardSkill creates cards with
spaced-repetition boxes. TestPrep generates, grades, and explains quizzes.
StudyPlanner creates daily tasks. ProgressAnalysis aggregates mastery and weak
topics.

Tutor, document, and general questions deliberately share a fallback skill.
That mapping is verified by the harness rather than left implicit.

---

## Slide 12 — Nine Integrated Tools (≈ 40 seconds)

Tools isolate side effects: reading PDFs, searching a student's document
chunks, safe calculation, flashcards, quiz generation, plan persistence,
progress queries, and file management.

Web search deserves a specific note. It requires a provider and an API key. In
the verified configuration it is not available, so the tool reports that
honestly, and the harness records the scenario as skipped rather than passed.
I do not claim a capability that was not exercised.

---

## Slide 13 — Memory and Personalization (≈ 40 seconds)

Personalization is opt-in. When it is enabled, StudyX selects relevant memories
owned by that student, injects them into the prompt, and reports that a memory
was used. When it is disabled, nothing is injected and the report is zero.

The API rejects secret-like memory content and instruction-override attempts.
Live tests verified both personalization states and confirmed that another
student cannot read, edit, or delete these memories.

Retrieval is lexical, not embedding-based. That is a documented limitation and
a clear next step.

---

## Slide 14 — Frontend Demonstration (≈ 30 seconds)

These are real screens, not mockups. The dashboard, notes, and flashcards pages
are shown. During the browser smoke test I registered an account, opened all
nine main pages, and confirmed that each page rendered its heading and its
empty or loaded state without errors.

The interface also handles loading, error, and empty states, which matters for a
demo where a new account starts with no data.

---

## Slide 15 — Harness Engineering (≈ 55 seconds)

The harness is what turns "the agent seems to work" into evidence. It runs the
real orchestrator, skills, tools, and memory services against an isolated
temporary database. It never reads student data.

The final full run contained sixty scenarios: fifty-nine passed, zero failed,
and one skipped. The skip is web search, because no provider is configured.
Skipped scenarios are excluded from the pass-rate denominator, not counted as
passes.

Execution is restricted to administrators, reports are timestamped, and
previous reports are preserved. The screenshot shows a routing run with ten
out of ten passed, executed from the dashboard.

---

## Slide 16 — Testing and Evaluation (≈ 50 seconds)

These are the final executed results. The backend suite passes 206 tests. The
frontend passes 39 component and integration tests. The live HTTP checks total
95 across three scripts, and the harness runs 60 scenarios.

The database check found sixteen tables with clean foreign keys and no orphan
rows. The production build succeeds; the only warning is an advisory about the
bundle size.

Testing also found a real defect: a tool error handler replaced an actionable
message with an exception class name. I fixed it and added a regression test.
The first attempt at that fix leaked provider text, and the existing suite
caught it — so I narrowed the fix. I mention this because the value of testing
is exactly this: it catches your own mistakes.

---

## Slide 17 — Challenges, Solutions and Future Work (≈ 45 seconds)

The main challenge was the absence of a paid model key. Instead of faking
output, I built a deterministic provider and a provider boundary, so every
test remains runnable and a real model can be added later.

The other challenges were cross-user security, non-deterministic AI output,
and preventing provider errors from leaking internal text. Each has a concrete
solution shown here.

Future work follows directly from the documented limitations: a real LLM with
quality evaluation, embedding-based retrieval, OCR, multi-turn conversations,
rate limiting and security headers, code splitting, admin-only harness reads,
and real device testing.

---

## Slide 18 — Conclusion (≈ 35 seconds)

In conclusion, StudyX is an integrated, modular, and tested study partner.
Eight modules share one authenticated workspace. Nine intents route to six
skills and nine tools through a single orchestrator. The system is verified by
206 backend tests, 39 frontend tests, and 95 live checks. And it is honest:
one scenario is skipped for a real reason, and the limitations are documented.

The project is ready for a live demonstration. Thank you for your attention —
I am happy to take questions.

---

## Timing summary

| Section | Slides | Time |
|---|---|---|
| Opening, agenda, problem | 1–4 | 2:30 |
| Objectives and solution | 5–6 | 1:10 |
| Architecture and stack | 7–9 | 2:05 |
| Agent, skills, tools, memory | 10–13 | 2:55 |
| Frontend and harness | 14–15 | 1:25 |
| Testing, challenges, conclusion | 16–18 | 2:10 |
| **Total** | **18** | **≈ 12 min** |

A 5–7 minute live demonstration can follow the script in
`StudyX-Live-Demo-Guide.md`. If time is short, demonstrate the homework flow and
the harness run, and summarise the remaining modules using slides 11–13.
