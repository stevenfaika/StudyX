# 1. Project Overview

## 1.1 Purpose of This Document

This document introduces StudyX, the university final-year project submitted for
assessment. It defines what the system is, who it serves, which feature modules
were delivered, and how the remaining five submission documents should be read.
It is a consolidation of the existing requirements, architecture, and quality
assurance records; where those records disagreed, the implemented system and the
final verification run of 2026-12-06 take precedence.

## 1.2 What StudyX Is

StudyX is an AI-assisted study partner for university students, delivered as a
six-layer monolithic web application with a pluggable agent subsystem. A student
registers an account, uploads study material, and interacts with the system in
two ways:

- through the AI Study Assistant, where a single natural-language request is
  routed by an agent orchestrator to one specialised study skill;
- through module pages that manage the artefacts produced by those skills, such
  as notes, flashcard sets, quizzes, study plans, progress charts, and documents.

The AI layer is deliberately request-response rather than autonomous. Each
request is validated, classified into one of nine intents, routed to one of six
study skills (with a general-question fallback), executed with optional tools,
validated, and logged. This design makes agent behaviour deterministic enough to
test and bounded enough to explain in an academic submission.

The default language-model provider is a deterministic mock, so the complete
system can be demonstrated offline without an API key. An OpenAI-compatible
provider can be enabled through environment configuration without changing
application code.

## 1.3 Target Users

| User | Description | Primary needs |
|---|---|---|
| University undergraduate student | The primary actor. Studies 3–6 courses per semester and prepares independently for examinations. | Fast explanations, usable study artefacts, visible progress, and ownership of personal data. |
| Course instructor or teaching assistant | Secondary, light usage. May inspect the system or generate reference material. | A clear demonstration of engineering process and reproducible evidence. |
| Project evaluator | Assesses requirements, design, implementation, and testing. | Traceable documentation and honest reporting of limitations. |
| Demonstration administrator | Runs the built-in evaluation harness during a presentation. | Controlled, authenticated access to evaluation runs and reports. |

The system does not implement institutional roles or multi-tenant administration.
All student data is scoped to the authenticated account that created it.

## 1.4 Feature Modules and Implementation Status

The project brief defines eight student-facing modules. The table below states
plainly what was delivered. "Implemented" means the workflow is available through
the real API and user interface and is covered by automated tests. "Partial"
means a usable core exists but a stated capability is absent.

| # | Module | Delivered capability | Status |
|---|---|---|---|
| 1 | AI Homework Helper | Text homework questions receive structured, step-by-step coaching; the skill may call the calculator, document search, and web search tools; a hint-only mode is supported; sessions are persisted. | Implemented |
| 2 | AI Notes Generator | Notes are generated from pasted text or a student-owned document, saved, listed, edited inline, and reopened. | Implemented |
| 3 | Flashcard Generator | Flashcard sets and cards are generated, listed, reviewed, and rescheduled with spaced-repetition fields. | Implemented |
| 4 | Test Preparation | Practice quizzes support multiple choice, true/false, and short answer; answers are graded, attempts persisted, and progress updated. Short-answer grading uses keyword overlap and advises manual review. | Implemented |
| 5 | AI Tutor | Tutor questions are accepted and answered through the general-question fallback skill, with memory context where available. There is no dedicated tutor skill, no persisted conversation, and no enforced Socratic follow-up. | Partial |
| 6 | Personalized Study Planner | A plan is generated from subjects, a deadline, and a daily time budget; tasks are persisted, can be completed, and can be deleted. | Implemented |
| 7 | Progress Analysis | Mastery, quiz performance, and topic weaknesses are computed from the authenticated student's real records, with an explicit "not enough data" state. | Implemented |
| 8 | Document Management | PDF, TXT, and Markdown uploads are validated, stored per user, text-extracted, listed, searched by metadata, and deleted. | Partial |

Two cross-cutting capabilities support the modules:

| Capability | Description | Status |
|---|---|---|
| Accounts and security | Registration, login, JWT bearer authentication, per-user data isolation, upload validation, and path-traversal guards. | Implemented |
| Memory and personalisation | Student-authored profile, preference, and context memories plus progress context derived at request time, with consent control and relevance retrieval. | Implemented |
| Evaluation harness | An isolated 60-scenario suite exercising routing, skills, tools, memory, security, output, and regression behaviour, accessible through an administrator-only API and a frontend page. | Implemented |

The principal partial areas are the AI Tutor (single-request fallback rather than
a conversational tutor) and Document Management (no OCR for scanned PDFs, no
embedding-based content search, and metadata-only listing search).

## 1.5 Architecture at a Glance

StudyX separates six layers: a React single-page frontend, a FastAPI API layer, a
service layer, an AI agent layer, a SQLAlchemy data layer over SQLite, and an LLM
provider abstraction. The backend exposes roughly forty endpoints across
authentication, documents, homework, notes, flashcards, quizzes, planner,
progress, memory, agent chat, evaluation harness, and execution logs. The
database contains sixteen tables, all reachable from `users` through foreign-key
relationships.

The agent layer contains an orchestrator, a skill registry, a tool registry, a
prompt manager, a response validator, a rule-based intent classifier, and a
memory manager. Six study skills and nine tools are registered at startup.
Detailed design is in `05-system-architecture.md` and `06-agent-architecture.md`.

## 1.6 Verification Evidence

The final quality assurance run on 2026-12-06 produced the following observed
results. They are reproduced without adjustment throughout this documentation
set.

| Check | Result |
|---|---|
| Backend test suite | 206 passed |
| Frontend component tests | 10 files, 39 tests passed |
| Production frontend build | Success; 845.54 kB JavaScript, 243.78 kB gzip |
| Live end-to-end journey | 40 / 40 checks passed |
| Live memory end-to-end | 24 / 24 checks passed |
| Step 11 system probe | 31 / 31 checks passed |
| Harness evaluation | 60 scenarios: 59 passed, 0 failed, 1 skipped; 100% over executed scenarios; average 306.1 ms; run `harness-20261205T163802Z-468` |
| Database integrity | 16 tables, foreign keys clean, no orphan rows |

The single skipped harness scenario concerns web search, which requires a search
provider to be configured. It is excluded from the pass-rate denominator rather
than counted as a pass.

## 1.7 Known Limitations

The following constraints are accepted and disclosed:

- The mock provider is the default; no real model quality was evaluated.
- Intent classification is rule-based, not model-based.
- The harness verifies structure, routing, persistence, and security, not factual
  accuracy.
- Web search is unavailable unless a provider and key are configured.
- Document search is metadata-only; there is no OCR and no embedding search.
- Harness results are readable by any authenticated user; execution is
  administrator-only and reports contain no personal data.
- Responsive behaviour was verified through component tests and breakpoint
  review, not physical devices.
- There is no rate limiting, no account lockout, and no security headers.
- Conversation turns are not persisted, and there is no multi-turn chat.
- The production bundle is not code-split.

## 1.8 How to Read This Documentation Set

| Document | Question it answers |
|---|---|
| `01-project-overview.md` | What is StudyX, for whom, and what was actually delivered? |
| `02-problem-statement.md` | Which student problems motivate the system, and what is out of scope? |
| `03-project-objectives.md` | What were the primary and secondary goals, and how is success evidenced? |
| `04-requirements-analysis.md` | Which functional and non-functional requirements were elicited and accepted? |
| `05-system-architecture.md` | How are the six layers, frontend, backend, data flow, and deployment organised? |
| `06-agent-architecture.md` | How does the nine-step agent pipeline work in detail? |

Readers seeking test evidence should continue to `13-system-testing.md` and
`14-security-and-performance.md`. The consolidated project report is
`StudyX-Final-Project-Report.md`. The authoritative source documents remain under
`docs/requirements/`, `docs/architecture/`, and `docs/testing/`.

The project resides at `D:\Trae\StudyX`. The backend entry point is
`backend/app/main.py`; the frontend entry point is `frontend/src/App.tsx`.
