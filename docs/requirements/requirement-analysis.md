# Requirement Analysis

## 1. Target Users

**Primary User: University Undergraduate Students**
- Age: 18–25
- Enrolled in a 4-year bachelor's degree program (any discipline: science, engineering, business, humanities)
- Owns a laptop and reliable internet access
- Comfortable using web applications but not necessarily software developers
- Studies independently and balances courses with part-time work or extracurriculars
- Common frustrations: stuck homework, inefficient summarization, poor exam preparation, lack of time

**Secondary User: University TAs / Instructors (light usage)**
- May use StudyX to generate example quizzes or reference explanations
- Not the primary design target; no role-based access control planned for Step 1

## 2. Problem Statement

University students juggle 3–6 courses per semester, each with homework, readings, and exams. Cognitive overload leads to several well-documented issues:

| Problem | Impact | Current Workaround |
|---------|--------|--------------------|
| Stuck homework with no immediate help | Falling behind in understanding; late submissions | Posting to forums (slow); copying from peers (unethical) |
| Manually summarizing 100+ page chapters | Hours of low-value effort; inconsistent quality | Using generic summarizers that lack course context |
| No active recall / spaced repetition | Rapid forgetting (Ebbinghaus curve) | Creating physical flashcards that go unused |
| Exam cramming without targeted practice | High stress, poor exam performance | Re-reading notes (passive, ineffective) |
| No visibility into personal progress | Blind spots remain hidden until exam time | Guessing which topics are "known" vs. "unknown" |

## 3. How StudyX Solves These Problems

StudyX combines **AI agent orchestration** with **personalized memory** to close each gap:

1. **AI Homework Helper** → Instant, step-by-step explanations tailored to the student's apparent level (memory manager provides context).
2. **AI Notes Generator** → Extracts key concepts from raw materials, structures them hierarchically, and cross-references prior notes.
3. **Flashcard Generator** → Automatically produces cloze-style and Q/A flashcards, and can feed them into the study planner's spaced-repetition schedule.
4. **Test Preparation** → Generates quizzes weighted toward weak areas (memory manager), grades answers, and explains each correct option.
5. **AI Tutor** → Opens a dialogue that adapts depth, asks Socratic questions, and tracks concept mastery over time.
6. **Study Planner** → Turns exam deadlines and course load into daily micro-tasks, adjusting the plan when the student falls behind.
7. **Progress Analysis** → Dashboards visualize topic mastery (Recharts), flashcard retention rates, and time allocation per subject.
8. **Document Management** → Single upload point for all materials; the agent can retrieve them by tag, topic, or recency.

## 4. Main Objectives (SMART)

| # | Objective | Success Metric |
|---|-----------|----------------|
| O1 | Deliver a working AI agent capable of routing 8+ distinct student intents | At least 8 skills registered in the Skill Registry, each with ≥1 tool dependency resolved |
| O2 | Provide a clean, responsive web interface across desktop and tablet | All core pages pass Lighthouse audit (accessibility ≥ 90, performance ≥ 80) |
| O3 | Store all user data locally or in a small SQLite database with zero external dependencies for persistence | Application runs on a single laptop without requiring cloud database services |
| O4 | Demonstrate configurable LLM provider swap with a single configuration change | Switching from "mock LLM" to an OpenAI-compatible provider requires editing one `.env` variable |
| O5 | Complete the software engineering lifecycle from requirements through testing | Repository contains requirements, architecture, detailed design, test plan, and executed test results |

## 5. Scope and Boundaries

### In Scope (Step 1 → Step 3)
- All 8 functional modules listed above
- AI agent architecture with 6 components (Orchestrator, Skill/Tool Registry, Memory Manager, Prompt Manager, LLM Interface)
- Single-user local deployment (SQLite, no authentication required)
- Document upload for PDF and plain text

### Out of Scope for This Project
- Multi-user accounts, authentication, or role-based access
- Cloud deployment, containerization, or Kubernetes
- Real-time collaboration between students
- Mobile-native apps (responsive web only)
- Integration with university LMS platforms (Moodle, Canvas, etc.)
- Audio/video processing (lecture transcription)
- Custom fine-tuning of LLMs (uses base/completed models via API)

## 6. Assumptions

| ID | Assumption | Impact if Wrong |
|----|-----------|-----------------|
| A1 | The student has reliable internet access when using StudyX (for LLM API calls) | Could add an offline fallback with a local smaller model (postponed) |
| A2 | LLM API costs are acceptable for a university project (low usage during demo) | Mock LLM provider will be implemented for development so demos don't depend on API quotas |
| A3 | SQLite performance is sufficient for a single student's data over one semester | If queries slow down, migrate to PostgreSQL (schema designed to make this easy) |
| A4 | Students will upload documents in common formats (PDF, .txt, .md) | Unusual formats (EPUB, DOCX) will not be supported; documented as limitation |
| A5 | AI-generated content is helpful but not always correct — students must use judgment | A "disclaimer" UI banner will be shown on all AI outputs |

## 7. Stakeholders

| Stakeholder | Interest |
|-------------|----------|
| **Student (end user)** | Daily usability, speed of responses, accuracy of AI help, privacy of study data |
| **Course Instructor / Advisor** | Quality of requirements documentation, completeness of software engineering lifecycle deliverables |
| **Evaluator (grading committee)** | Demonstration of architecture understanding, code quality, testing evidence |
