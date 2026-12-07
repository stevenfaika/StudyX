# 2. Problem Statement

## 2.1 Purpose

This document states the educational problem that StudyX was built to address.
It describes the difficulties experienced by university students, explains why
the tools commonly used to cope with those difficulties are insufficient, and
defines the specific gap that the project attempts to close. It also states the
scope boundaries so that the delivered system is judged against the problem it
actually claims to solve.

## 2.2 Context

A university undergraduate typically studies several courses in parallel. Each
course combines lectures, readings, assignments, and examinations, and the
student is expected to organize this workload independently. The resulting
difficulty is not a shortage of information: lecture slides, textbooks, and
recorded material are abundant. The difficulty is converting that material into
understanding, retention, and timely practice without consuming disproportionate
time.

StudyX treats this as an integration problem. A student needs explanation,
summarisation, recall practice, assessment, planning, and progress feedback, and
those activities are normally spread across unrelated applications. The project
investigates whether a single, locally owned application with a bounded AI agent
can reduce the friction between them.

## 2.3 Student Pain Points

| ID | Pain point | Observable impact |
|---|---|---|
| P1 | A student becomes stuck on a homework problem outside teaching hours and cannot obtain an explanation of the reasoning. | The student either waits, copies an answer without understanding it, or abandons the task. |
| P2 | Summarising long readings and slide decks is repetitive manual work. | Study time is spent transcribing rather than learning, and the quality of notes varies with fatigue. |
| P3 | Passive re-reading replaces active recall, so material is forgotten quickly. | The student recognises content in review but cannot retrieve it during an examination. |
| P4 | Examination preparation is undirected because the student does not know which topics are weak. | Practice is spread evenly or concentrated on comfortable material, leaving genuine gaps untouched. |
| P5 | Study planning is informal and easily disrupted. | Deadlines collide, daily workload is unrealistic, and the student cannot see whether the plan is being followed. |

These pain points interact. Poor notes make recall harder, weak recall makes
examination practice less effective, and ineffective practice makes progress
invisible. A tool that addresses only one point leaves the surrounding friction
in place.

## 2.4 Why Existing Tools Fall Short

| Existing approach | What it provides | Why it is insufficient |
|---|---|---|
| Search engines and forums | Access to explanations and prior discussions. | Results are generic, not grounded in the student's own material; quality and relevance vary; no record of what was studied. |
| General-purpose chat assistants | Fluent answers to arbitrary questions. | The student must repeatedly supply context; conversations are not connected to uploaded course documents; outputs are not persisted as study artefacts; accuracy cannot be inspected. |
| Document summarisers | Condensed text from a file. | Summaries are isolated from flashcards, quizzes, and progress; they do not support recall practice or planning. |
| Flashcard applications | Spaced-repetition review. | Cards must be authored manually, and the application has no view of the student's documents, quizzes, or weak topics. |
| Learning management systems | Course delivery, deadlines, and grades. | They organise institutional content but do not provide personal explanation, note generation, or adaptive practice. |
| Manual note-taking and paper planners | Full student control. | Consistency and scheduling depend entirely on discipline; no automated feedback and no consolidated record. |

The common shortcoming is fragmentation. Each tool solves a fragment while the
student remains responsible for moving context between them. A second shortcoming
is opacity: general assistants provide answers without exposing which source,
tool, or assumption produced them, which is inappropriate for academic work where
understanding matters more than output.

## 2.5 The Gap StudyX Addresses

StudyX addresses the gap between **generic AI assistance** and **course-specific
study workflow**. It provides:

1. **One context boundary.** Uploaded documents, generated notes, flashcards,
   quizzes, plans, and memories belong to one authenticated student account.
2. **One routing layer.** A single request is classified and sent to a
   specialised skill rather than handled by an undifferentiated chat interface.
3. **Artefacts rather than transcripts.** The output of a skill is persisted as a
   note, card set, quiz, plan, or progress record that the student can revisit.
4. **Grounded tool use.** Skills call explicit tools such as a PDF reader, a
   document search, a calculator, or a progress query, and retrieved content is
   treated as untrusted reference data rather than instruction.
5. **Honest boundaries.** When the configured provider is the deterministic mock,
   or when web search is unconfigured, the system says so instead of presenting
   simulated output as verified knowledge.
6. **Local ownership.** Persistence is a local SQLite database, and external
   calls occur only to an explicitly configured LLM endpoint or optional search
   provider.

This is a narrower claim than "an AI that studies for the student". The system
supports the student's own study process and makes the limits of its assistance
visible.

## 2.6 Scope Boundaries

### In scope

- Eight student-facing modules: homework help, notes, flashcards, test
  preparation, tutoring, study planning, progress analysis, and document
  management.
- Single-user accounts with authentication and strict per-user data isolation.
- PDF, TXT, and Markdown documents up to the configured upload limit.
- A configurable LLM provider with a deterministic offline default.
- A nine-step agent pipeline, six study skills, and nine tools.
- An isolated evaluation harness and an administrator-only execution interface.
- A responsive React single-page client and a documented HTTP API.

### Out of scope

- Multi-tenant institutions, role hierarchies, or classroom collaboration.
- Native mobile applications; the client is a responsive web application.
- Integration with Moodle, Canvas, or other learning management systems.
- Audio or video transcription, OCR for image-only PDFs, and handwriting input.
- Embedding-based semantic retrieval or a vector database.
- Model fine-tuning or training.
- Real-time collaborative editing.
- Cloud deployment, container orchestration, or horizontal scaling.
- Plagiarism detection or automatic submission of student work.

These exclusions are deliberate. Each would add substantial infrastructure or
evaluation burden without strengthening the core argument of the project, which
is that a bounded agent architecture can integrate study support credibly.

## 2.7 Assumptions and Constraints

| ID | Assumption or constraint | Consequence |
|---|---|---|
| A1 | A single student uses one account on one machine for a semester. | SQLite and a single-process deployment are sufficient. |
| A2 | Documents are digitised, machine-readable PDFs, TXT, or Markdown. | Scanned PDFs are detected and reported, not silently misread. |
| A3 | Internet access is available only when a real LLM or web search provider is configured. | The mock provider and offline workflows remain demonstrable. |
| A4 | AI output can be wrong and must not be treated as authoritative. | Responses carry warnings; the mock provider never fabricates academic content. |
| A5 | Academic integrity remains the student's responsibility. | The system coaches and explains but does not produce submittable essays. |

## 2.8 Problem-to-Capability Mapping

| Pain point | Primary response | Supporting response |
|---|---|---|
| P1 Homework stuck | Homework helper with step-by-step coaching and calculator tool. | Document search and optional web search; hint-only mode. |
| P2 Manual summarisation | Notes skill over pasted text or an owned document. | Inline editing and persistent storage for later revision. |
| P3 Passive review | Flashcard generation and spaced-repetition review. | Due-card retrieval and review history. |
| P4 Undirected exam preparation | Quiz generation, auto-grading, and weak-topic reporting. | Progress analysis computed from real attempts. |
| P5 Informal planning | Study planner with deadline and daily-hour budgeting. | Task completion and deletion, with profile-based defaults. |

The mapping is intentionally partial in two places. Tutoring is a fallback rather
than a dedicated conversational skill, and document management supports metadata
search rather than semantic retrieval. Both are recorded as limitations rather
than presented as completed capabilities.
