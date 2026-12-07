# Functional Requirements

## Document Conventions

- **FR-{id}**: Functional Requirement identifier
- **AI-{id}**: AI Agent Component identifier
- **Priority**: P0 (must have), P1 (should have), P2 (nice to have)
- Each requirement is testable: a clear observable behavior or output is specified

---

## 1. AI Homework Helper

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-HW-01 | The system shall accept a homework problem input as typed text, an uploaded image, or a PDF snippet. | P0 |
| FR-HW-02 | The system shall return a step-by-step explanation of the solution, with each step labeled and justified. | P0 |
| FR-HW-03 | The system shall allow the student to ask follow-up questions about any step without resubmitting the full problem. | P0 |
| FR-HW-04 | The system shall store the solved problem, steps, and the student's follow-up questions in the Memory Manager, tagged by course and topic. | P1 |
| FR-HW-05 | The system shall include a "I don't understand step X" button that triggers a simpler, more detailed re-explanation of that step. | P1 |
| FR-HW-06 | The system shall show a disclaimer on all AI-generated solutions stating that the answer may not be correct. | P0 |

## 2. AI Notes Generator

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-NT-01 | The system shall accept uploads of PDF, plain text, and Markdown documents as source material. | P0 |
| FR-NT-02 | The system shall parse the document to extract text, then generate structured notes with headings, bullet points, and key-term definitions. | P0 |
| FR-NT-03 | The system shall allow the student to choose a note style: **concise summary**, **detailed outline**, or **exam-focused** (predicted exam questions). | P1 |
| FR-NT-04 | The system shall highlight or bold key concepts and definitions extracted from the source. | P0 |
| FR-NT-05 | The system shall store generated notes in Document Management, associated with the source document. | P0 |
| FR-NT-06 | The system shall allow the student to edit the generated notes inline and save revisions. | P1 |

## 3. Flashcard Generator

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-FC-01 | The system shall generate flashcards from any document or note stored in Document Management. | P0 |
| FR-FC-02 | The system shall support two flashcard types: **Q/A** (question on front, answer on back) and **cloze deletion** (key term hidden). | P0 |
| FR-FC-03 | The system shall let the student specify the number of flashcards to generate (range: 5–50). | P1 |
| FR-FC-04 | The system shall present flashcards in a study mode with "I remembered it" / "I forgot it" buttons. | P0 |
| FR-FC-05 | The system shall apply a spaced-repetition interval (e.g., 1d, 3d, 7d, 14d) based on the student's self-reported recall. | P1 |
| FR-FC-06 | The system shall store each flashcard's review history in the Memory Manager. | P0 |

## 4. Test Preparation

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-TP-01 | The system shall generate a practice quiz or mock exam from selected documents or notes. | P0 |
| FR-TP-02 | The system shall support question types: **multiple choice**, **short answer**, and **true/false**. | P0 |
| FR-TP-03 | The system shall let the student specify the number of questions and difficulty level (easy / medium / hard). | P1 |
| FR-TP-04 | The system shall auto-grade multiple-choice and true/false answers immediately upon submission. | P0 |
| FR-TP-05 | The system shall provide an explainer for each question after grading, including why each distractor is wrong. | P0 |
| FR-TP-06 | The system shall record quiz results in the Memory Manager and update topic mastery scores. | P0 |

## 5. AI Tutor

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-TU-01 | The system shall provide a chat interface where the student can ask any open-ended question about a course topic. | P0 |
| FR-TU-02 | The tutor shall retrieve relevant prior notes, flashcards, and homework solutions from the Memory Manager to ground its answers. | P0 |
| FR-TU-03 | The tutor shall adapt explanation depth: if the student asks "explain simpler," subsequent answers shall use simpler language. | P1 |
| FR-TU-04 | The tutor shall ask Socratic follow-up questions to verify understanding, rather than only giving direct answers. | P1 |
| FR-TU-05 | The tutor conversation shall be persistent — closing and reopening the session preserves the dialogue. | P0 |

## 6. Personalized Study Planner

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-SP-01 | The student shall be able to enter upcoming exams with dates, course names, and estimated difficulty (1–5). | P0 |
| FR-SP-02 | The system shall generate a daily study plan that balances all exams, prioritizes the closest/hardest exams, and accounts for a configurable daily study-hour limit. | P0 |
| FR-SP-03 | The planner shall incorporate spaced-repetition review sessions for due flashcards into the daily plan. | P1 |
| FR-SP-04 | The student shall be able to mark plan items as "completed" or "skipped." | P0 |
| FR-SP-05 | The planner shall regenerate remaining tasks if the student falls behind by more than one day. | P1 |

## 7. Progress Analysis

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-PA-01 | The system shall display a dashboard with charts (via Recharts) showing: topic mastery over time, flashcard retention rate, quiz score trend, and study-time allocation per course. | P0 |
| FR-PA-02 | The system shall compute a **topic mastery score** (0–100) based on quiz performance, flashcard recall, and tutor conversation signals. | P0 |
| FR-PA-03 | The dashboard shall highlight weak topics (mastery < 50) and recommend specific actions (e.g., "generate more flashcards for Topic X"). | P1 |
| FR-PA-04 | All charts shall be filterable by date range and course. | P1 |

## 8. Document Management

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-DM-01 | The student shall be able to upload PDFs, plain text, and Markdown files via a drag-and-drop or file-picker UI. | P0 |
| FR-DM-02 | Each document shall be stored with a user-defined course tag and an auto-generated topic tag (derived by the AI agent). | P0 |
| FR-DM-03 | The student shall be able to search documents by name, course tag, or auto-tagged topic. | P0 |
| FR-DM-04 | The student shall be able to delete documents and their associated generated notes/flashcards. | P0 |
| FR-DM-05 | The system shall display document metadata: upload date, file size, word count. | P1 |

---

## AI Agent Component Requirements

### Agent Orchestrator

| ID | Requirement | Priority |
|----|-------------|----------|
| AI-OR-01 | The Orchestrator shall receive a user input and classify it into one or more intent types (homework help, note generation, flashcard creation, etc.). | P0 |
| AI-OR-02 | The Orchestrator shall route the intent to the appropriate Skill and pass required context (user history, selected documents). | P0 |
| AI-OR-03 | The Orchestrator shall support multi-step workflows where one skill's output feeds into another (e.g., note generation → flashcard creation). | P1 |
| AI-OR-04 | The Orchestrator shall gracefully handle unknown intents by asking a clarifying question rather than failing. | P0 |

### Skill Registry

| ID | Requirement | Priority |
|----|-------------|----------|
| AI-SK-01 | The Skill Registry shall maintain a catalog of all available skills with: name, description, trigger keywords, required tools, and input/output schema. | P0 |
| AI-SK-02 | New skills shall be registerable via a decorator or explicit registration call without modifying Orchestrator code (open/closed principle). | P0 |
| AI-SK-03 | The registry shall expose a `list_skills()` endpoint for the UI to display available capabilities. | P1 |

### Tool Registry

| ID | Requirement | Priority |
|----|-------------|----------|
| AI-TL-01 | The Tool Registry shall manage concrete tools (PDF parser, text calculator, quiz grader, spaced-repetition scheduler, etc.) and make them available to skills via a unified interface. | P0 |
| AI-TL-02 | Each tool shall declare its input/output schema using Pydantic models. | P0 |
| AI-TL-03 | Tools shall be mockable for testing — the registry shall support swapping a real tool for a fake one in test mode. | P0 |

### Memory Manager

| ID | Requirement | Priority |
|----|-------------|----------|
| AI-MM-01 | The Memory Manager shall store and retrieve: user profile, conversation history, document metadata, generated notes, flashcards, flashcard review history, quiz results, topic mastery scores, and study-plan state. | P0 |
| AI-MM-02 | The Memory Manager shall provide a semantic retrieval function that returns prior notes/conversations relevant to a given query (used by the Tutor and Homework Helper). | P1 |
| AI-MM-03 | All Memory Manager writes shall be persisted to SQLite via SQLAlchemy; reads may be cached in memory. | P0 |

### Prompt Manager

| ID | Requirement | Priority |
|----|-------------|----------|
| AI-PM-01 | The Prompt Manager shall store all prompt templates as versioned strings with named placeholders (e.g., `{student_level}`, `{prior_notes}`). | P0 |
| AI-PM-02 | The Prompt Manager shall dynamically inject context retrieved from the Memory Manager into prompts before sending them to the LLM. | P0 |
| AI-PM-03 | Prompt templates shall be stored as plain files (or database rows) so they can be edited without changing Python code. | P1 |

### LLM Provider Interface

| ID | Requirement | Priority |
|----|-------------|----------|
| AI-LL-01 | The system shall define an abstract `LLMProvider` interface with methods: `complete(prompt: str) -> str` and `complete_with_system(system: str, user: str) -> str`. | P0 |
| AI-LL-02 | At least two concrete implementations shall be provided: a **mock provider** (returns deterministic canned responses) for development/testing, and an **OpenAI-compatible provider** (calls an API endpoint). | P0 |
| AI-LL-03 | The active provider shall be selectable via a single environment variable (e.g., `LLM_PROVIDER=mock`). | P0 |
| AI-LL-04 | The interface shall support configurable parameters: model name, temperature, max tokens. | P1 |
