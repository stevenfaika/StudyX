# 4. Requirements Analysis

## 4.1 Purpose and Method

This document consolidates the requirements elicited for StudyX. Requirements
derive from the pain points in `02-problem-statement.md`, were refined through
architecture, and were verified during system testing. Each functional
requirement carries an identifier and a delivery status. "Partial" means a
capability exists only in a qualified form and the gap is documented.

## 4.2 Target Users and Personas

| Persona | Profile | Goals |
|---|---|---|
| P-01 Independent undergraduate | Studies several courses and prepares alone on a laptop. | Understand homework, summarise material, practise recall, identify weak topics. |
| P-02 Exam-focused reviser | Has an approaching examination and accumulated material. | Convert material into quizzes and cards; follow a realistic daily plan. |
| P-03 Evaluator or demonstrator | Assesses or presents the project. | Reproduce results, inspect routing, confirm isolation and security. |

## 4.3 Functional Requirements

### AI Homework Helper
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-HW-01 | Accept a typed homework problem of at least a minimal length. | P0 | Implemented |
| FR-HW-02 | Return separated givens, assumptions, reasoning steps, and a final answer. | P0 | Implemented |
| FR-HW-03 | Support hint-only mode, persist the session, and accept images or scans. | P1 | Hint and persistence implemented; image input not implemented |

### AI Notes Generator
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-NT-01 | Generate structured notes from pasted text or an owned document. | P0 | Implemented |
| FR-NT-02 | Persist notes, associate them with the source document, and allow reopening. | P0 | Implemented |
| FR-NT-03 | Allow inline editing and saving of generated notes. | P1 | Implemented |

### Flashcard Generator
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-FC-01 | Generate cards into a persisted flashcard set. | P0 | Implemented |
| FR-FC-02 | List sets and cards with per-set card counts. | P0 | Implemented |
| FR-FC-03 | Review cards with remembered/forgotten outcomes and next-review scheduling; update or delete a card. | P0 | Implemented |

### Test Preparation
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-TP-01 | Generate a practice quiz from supplied material. | P0 | Implemented |
| FR-TP-02 | Support multiple-choice, true/false, and short-answer questions. | P0 | Implemented |
| FR-TP-03 | Grade submissions and report per-question and total results. | P0 | Implemented |
| FR-TP-04 | Persist attempts and update progress; grade short answers semantically. | P0 | Persistence implemented; semantic short-answer grading not implemented |

### AI Tutor
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-TU-01 | Answer open-ended questions with an explanatory response. | P0 | Implemented via fallback |
| FR-TU-02 | Use retrieved student memories as context when available. | P1 | Implemented via fallback |
| FR-TU-03 | Maintain a multi-turn conversation and require a Socratic follow-up. | P1 | Not implemented |

### Personalized Study Planner
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-SP-01 | Accept subjects, a deadline, and a daily study-hour budget. | P0 | Implemented |
| FR-SP-02 | Generate daily tasks without exceeding the daily budget. | P0 | Implemented |
| FR-SP-03 | Persist plans and tasks; allow completion, deletion, and title or duration editing. | P0 | Completion and deletion implemented; editing not implemented |

### Progress Analysis
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-PA-01 | Compute mastery and quiz trends from real student records. | P0 | Implemented |
| FR-PA-02 | Report weak topics and an explicit "not enough data" state. | P0 | Implemented |
| FR-PA-03 | Render charts and filter them by date range and course. | P1 | Charts implemented; filtering not implemented |

### Document Management
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-DM-01 | Upload PDF, TXT, and Markdown files with type and size validation. | P0 | Implemented |
| FR-DM-02 | Store files per user and reject path traversal. | P0 | Implemented |
| FR-DM-03 | Extract PDF text and detect scanned documents. | P0 | Implemented |
| FR-DM-04 | List and search documents by filename and tags. | P1 | Metadata-only |
| FR-DM-05 | Delete a document and its stored file; search content or support OCR. | P0 | Deletion implemented; content search and OCR not implemented |

### Agent and Evaluation
| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-AG-01 | Classify nine intents deterministically and route to one skill. | P0 | Implemented |
| FR-AG-02 | Validate, log, and reject invalid or unsupported requests gracefully. | P0 | Implemented |
| FR-AG-03 | Provide an isolated harness with administrator-only execution. | P1 | Implemented |

## 4.4 Non-Functional Requirements

### Performance
| ID | Requirement | Verification |
|---|---|---|
| NFR-P-01 | Tool and provider calls must respect configured timeouts. | Registry timeout handling and provider tests. |
| NFR-P-02 | Agent scenarios must complete without unbounded execution. | Harness averaged 306.1 ms across 60 scenarios. |
| NFR-P-03 | The production client must build from a clean checkout. | Build succeeded; 845.54 kB JavaScript, 243.78 kB gzip. |

### Security
| ID | Requirement | Verification |
|---|---|---|
| NFR-S-01 | Protected endpoints require a valid JWT bearer token. | HS256, 60-minute expiry; authentication and E2E tests. |
| NFR-S-02 | Passwords must use a strong adaptive hash; every record must be user-scoped. | bcrypt cost 12; user-scoped queries; foreign identifiers rejected. |
| NFR-S-03 | Uploads must be restricted and isolated; secrets must never be logged. | Extension and size limits, per-user directory, `.env` configuration. |
| NFR-S-04 | Rate limiting, lockout, and security headers should precede shared deployment. | Not implemented; documented hardening item. |

### Usability
| ID | Requirement | Verification |
|---|---|---|
| NFR-U-01 | Primary workflows must use labelled, keyboard-reachable controls. | Accessibility review; labels and `aria` attributes. |
| NFR-U-02 | Data pages must provide loading, empty, and error states. | Component tests and browser smoke test. |
| NFR-U-03 | Simulated or AI-generated output must be visibly disclosed. | Mock warnings and provider labels in responses and UI. |
| NFR-U-04 | Layouts must adapt to desktop and narrow viewports. | Component tests and breakpoint review; no physical-device test. |

### Maintainability
| ID | Requirement | Verification |
|---|---|---|
| NFR-M-01 | Routes, services, agent, models, and schemas must remain separated. | Backend directory and import audit. |
| NFR-M-02 | Agent contracts must be typed. | Pydantic tool schemas and registry contracts. |
| NFR-M-03 | New skills and tools must be registrable without orchestrator changes. | Registry builders and duplicate protection. |
| NFR-M-04 | Behaviour must be covered by automated tests and a harness. | 206 backend tests, 39 frontend tests, 60 harness scenarios. |

## 4.5 Main Use Cases

| ID | Use case | Actor | Outcome |
|---|---|---|---|
| UC-01 | Register, log in, reach the dashboard. | Student | Authenticated session in a protected layout. |
| UC-02 | Ask a homework question. | Student | Structured coaching and a persisted session. |
| UC-03 | Generate, edit, reopen notes; generate and review cards. | Student | Stored artefacts with review scheduling. |
| UC-04 | Generate and submit a quiz. | Student | Graded attempt and updated progress. |
| UC-05 | Create a plan, complete a task, and upload or delete a document. | Student | Persisted tasks and managed documents. |
| UC-06 | Run the harness and inspect the report. | Administrator | Isolated run with JSON and Markdown reports. |

## 4.6 System Requirements

- **Backend runtime:** Python 3.11 or later.
- **Backend dependencies:** FastAPI, SQLAlchemy 2.0 async, aiosqlite, Pydantic v2,
  PyMuPDF, HTTPX, JWT support, and bcrypt.
- **Database:** a SQLite file created automatically at startup; no external server.
- **Frontend runtime:** Node.js 18 or later, as required by Vite 6.
- **Frontend stack:** React 18, TypeScript, Vite 6.0.7, Tailwind, React Router,
  Recharts, Axios, React Hook Form, Lucide, Vitest, and React Testing Library.
- **Browsers:** current Chrome, Edge, and Firefox. Safari was not specifically verified.
- **Network and configuration:** none for the mock provider; `backend/.env` and
  `frontend/.env.local` supply runtime settings.

## 4.7 Acceptance Criteria

| ID | Criterion | Evidence |
|---|---|---|
| AC-01 | A registered student can authenticate and reach every protected page. | Live E2E 40/40; authentication tests. |
| AC-02 | Homework, notes, flashcards, quizzes, and plans can be created and persisted. | Module tests; live journey. |
| AC-03 | Notes can be edited and reopened; cards can be reviewed. | Component and API tests. |
| AC-04 | A quiz can be submitted, graded, and recorded; plans respect the budget. | Quiz, progress, and planner tests. |
| AC-05 | Progress reflects only the authenticated student's records. | Progress and security tests. |
| AC-06 | Documents can be uploaded, searched by metadata, and deleted. | Document tests; live journey. |
| AC-07 | Invalid or unsupported requests produce controlled responses. | Orchestrator and error-envelope tests. |
| AC-08 | The harness separates passed, failed, and skipped outcomes. | 59 passed, 0 failed, 1 skipped. |
| AC-09 | Foreign identifiers cannot be read or modified across accounts. | Security scenarios at 100%. |

Criteria for image input, semantic search, multi-turn tutoring, chart filtering,
and semantic short-answer grading are excluded because those capabilities were
not delivered.
