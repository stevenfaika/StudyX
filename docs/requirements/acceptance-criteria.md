# Acceptance Criteria

## Conventions

- Each criterion is **measurable** and **binary** (pass / fail)
- A feature is considered complete when **all** its acceptance criteria pass
- "Pass" means the behavior described is observable through the UI or API

---

## 1. AI Homework Helper

| ID | Criterion |
|----|-----------|
| AC-HW-01 | Given a typed problem like "find the derivative of f(x) = x³ + 2x − 1", the system returns a response containing ≥ 3 numbered or clearly separated reasoning steps followed by a clearly labeled "Final Answer" line. |
| AC-HW-02 | A "Disclaimer: AI-generated content may be inaccurate" message is visible below every AI solution. |
| AC-HW-03 | After receiving a solution, clicking a button labeled "Explain step 2 in simpler terms" returns a response that references step 2 specifically (verifiable by substring match of the original step's content). |
| AC-HW-04 | Solved problem + steps + follow-up questions are retrievable later by searching the Memory Manager via the tutor or progress-analysis view. |

## 2. AI Notes Generator

| ID | Criterion |
|----|-----------|
| AC-NT-01 | Uploading a 50-page PDF and clicking "Generate Notes" produces structured output with ≥ 3 hierarchical heading levels within 15 seconds (wall-clock time). |
| AC-NT-02 | Generated notes contain at least 3 bolded key terms that also appear in the source PDF (verifiable by grep). |
| AC-NT-03 | The student can switch between Concise / Detailed / Exam-Focused styles and the regenerated notes differ in average line count and predicted-exam-question presence. |
| AC-NT-04 | The notes editor accepts inline typing changes; refreshing the page preserves the changes. |

## 3. Flashcard Generator

| ID | Criterion |
|----|-----------|
| AC-FC-01 | Given a selected document, clicking "Generate 20 Flashcards" produces exactly 20 cards stored in the flashcard table with front/back text populated. |
| AC-FC-02 | At least 30% of generated cards use cloze-deletion format (a `{{term}}` pattern is present in the front text). |
| AC-FC-03 | In study mode, clicking "I forgot" sets the next-review date to **1 day from now**; clicking "I remembered it" sets it to **3 days from now** (hard-coded initial SRS). |
| AC-FC-04 | The back of the card is hidden until the student clicks a "Show answer" action. |

## 4. Test Preparation

| ID | Criterion |
|----|-----------|
| AC-TP-01 | Generating a 10-question multiple-choice quiz produces exactly 10 questions, each with exactly 4 options and one correct answer marked. |
| AC-TP-02 | Submitting answers auto-grades and shows, for each question, whether it was correct plus a text explainer of ≥ 2 sentences. |
| AC-TP-03 | Quiz results update topic mastery scores in the Memory Manager (verifiable by reading the mastery table). |
| AC-TP-04 | Setting difficulty to "hard" produces questions that, on average, ask about deeper (3rd-level) concepts rather than surface-level definitions (judged by a rubric or keyword heuristic). |

## 5. AI Tutor

| ID | Criterion |
|----|-----------|
| AC-TU-01 | Asking a tutor question that matches content in prior notes yields a response that explicitly references that prior content (verifiable by substring or embedding similarity). |
| AC-TU-02 | Every tutor response ends with a question or prompt inviting further dialogue (e.g., "Does that make sense?" or "Want to work through an example?"). |
| AC-TU-03 | Closing and reopening the tutor tab within 10 minutes preserves the full conversation history. |
| AC-TU-04 | Typing "explain simpler" causes at least the **next** response to use simpler wording (measured by shorter average sentence length). |

## 6. Personalized Study Planner

| ID | Criterion |
|----|-----------|
| AC-SP-01 | Entering 3 exams with dates 14, 7, and 3 days from now yields a daily plan where the 3-day exam gets proportionally more daily tasks than the 14-day exam. |
| AC-SP-02 | The daily plan never exceeds the configurable daily study-hour limit (default 3 hours). |
| AC-SP-03 | Daily plan includes any flashcards due on that day (from the SRS scheduler). |
| AC-SP-04 | Marking a task as "done" persists to the database; refreshing the page still shows it as done. |

## 7. Progress Analysis

| ID | Criterion |
|----|-----------|
| AC-PA-01 | The dashboard renders within 2 seconds and contains at least 3 distinct charts built with Recharts. |
| AC-PA-02 | A topic with a mastery score < 50 is visually highlighted (e.g., red background, warning icon) in the mastery chart. |
| AC-PA-03 | Filtering by course name reduces all dashboard charts to only that course's data. |

## 8. Document Management

| ID | Criterion |
|----|-----------|
| AC-DM-01 | Uploading a valid PDF, .txt, or .md file stores it on disk and creates a row in the document table containing filename, upload timestamp, file size, and user-defined course tag. |
| AC-DM-02 | Uploading a file > 20 MB returns a user-visible error without creating any database row. |
| AC-DM-03 | Uploading a non-supported file type (e.g., `.exe`) returns a user-visible error. |
| AC-DM-04 | Clicking "Delete" on a document removes the file from disk, the row from the database, and any notes/flashcards derived from it (or reassigns them to "unattached"). |

---

## AI Agent Component Acceptance Criteria

### Agent Orchestrator

| ID | Criterion |
|----|-----------|
| AC-OR-01 | Giving the Orchestrator the input "help me with this calculus problem" classifies it into the **homework_helper** skill without ambiguity (confidence ≥ 0.8). |
| AC-OR-02 | Giving the Orchestrator an ambiguous input like "I need help studying" triggers a clarifying question rather than invoking any skill. |
| AC-OR-03 | Orchestrator supports the multi-step pipeline: upload document → generate notes → generate flashcards (each step's output passed to the next). |

### Skill Registry

| ID | Criterion |
|----|-----------|
| AC-SK-01 | Calling `SkillRegistry.list_skills()` returns a list containing at least **8 registered skills** (one per functional module). |
| AC-SK-02 | Registering a new skill via a decorator does not require modifying any existing Orchestrator or registry source file. |

### Tool Registry

| ID | Criterion |
|----|-----------|
| AC-TL-01 | Each registered tool has a Pydantic model for its input and a Pydantic model for its output. |
| AC-TL-02 | In test mode, a registered tool returns mock data without invoking real external services. |

### Memory Manager

| ID | Criterion |
|----|-----------|
| AC-MM-01 | All write operations on the Memory Manager persist to SQLite; stopping and restarting the application preserves the data. |
| AC-MM-02 | A semantic retrieval call with a query like "what were the key points about dynamic programming?" returns ≥ 1 relevant prior note (when one exists). |

### Prompt Manager

| ID | Criterion |
|----|-----------|
| AC-PM-01 | Prompt templates are loaded from files (not Python string literals); editing a template file and restarting the app changes the agent's behavior. |
| AC-PM-02 | When `{prior_notes}` placeholder is present in a template, the Prompt Manager injects content retrieved from the Memory Manager before sending to the LLM. |

### LLM Provider Interface

| ID | Criterion |
|----|-----------|
| AC-LL-01 | Switching `LLM_PROVIDER=mock` to `LLM_PROVIDER=openai_compatible` via `.env` changes the runtime provider without any code changes. |
| AC-LL-02 | The mock provider returns deterministic output for a given prompt (identical input → identical output), suitable for reproducible tests. |

---

## Overall Project Completion Gate

All of the following must be true before the project is considered "Step 1 complete":

1. ✅ All 5 requirement documents exist under `docs/requirements/`
2. ✅ All 8 functional modules have ≥ 5 acceptance criteria each
3. ✅ All 6 AI agent components have ≥ 2 acceptance criteria each
4. ✅ Non-functional requirements are quantified (specific numbers, not vague adjectives)
5. ✅ README.md is present at project root with introduction, objectives, features, and tech stack
