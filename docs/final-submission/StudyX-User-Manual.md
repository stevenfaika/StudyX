# StudyX User Manual

**Version:** 1.0
**Date:** 6 December 2026
**Audience:** Students using StudyX for the first time; instructors installing it for a demonstration.

All screenshots in this manual were captured from the working StudyX
application during final system testing. They show a test account named
“UI QA Student” with an empty or freshly generated workspace.

---

## 1. What StudyX does

StudyX is a web-based study workspace. You can:

- ask questions and receive step-by-step homework explanations;
- generate structured study notes from material you provide;
- create and review spaced-repetition flashcards;
- generate practice quizzes, answer them, and see your score;
- build a study plan with daily tasks;
- view progress analytics based on your real quiz and task activity;
- upload, search, download, and delete study documents;
- personalise the assistant using saved memories.

The default configuration uses a deterministic mock AI provider so the
application works without an API key. The interface labels responses with the
provider name (`mock`). A real provider can be enabled by the administrator.

---

## 2. Installation and launch

### 2.1 Requirements

- Python 3.11 or newer
- Node.js 18 or newer and npm
- A modern browser (Chrome, Edge, or Firefox)

### 2.2 Start the backend

```bash
cd backend
copy .env.example .env        # Windows; use cp on macOS/Linux
# open .env and set SECRET_KEY to a long random string
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

The database and all tables are created automatically on first start.
Swagger UI is available at `http://localhost:8000/docs`.

### 2.3 Start the frontend

In a second terminal:

```bash
cd frontend
copy .env.example .env.local  # VITE_API_BASE_URL=http://localhost:8000
npm install
npm run dev
```

Open the URL printed by Vite, normally `http://localhost:5173`.

---

## 3. Register an account

Open the application. On the authentication screen, choose **Create account**
if it is not already selected.

![Registration screen](assets/01-register.jpg)

1. Enter a **display name** (optional but recommended; it appears in the sidebar).
2. Enter a valid **email** address. Each email can be used once.
3. Enter a **password** of at least six characters.
4. Confirm the password and submit.

If the email is already registered, StudyX shows a clear error and keeps the
form open. If the password or email is invalid, the field-level validation
explains the problem.

---

## 4. Log in

Returning users enter their email and password on the same screen and submit.
Invalid credentials produce a generic “Invalid email or password” message. After
a successful login you are redirected to the dashboard. Your session persists
across page refreshes until the token expires or you log out.

---

## 5. Dashboard

![Dashboard](assets/02-dashboard.jpg)

The dashboard is the home page. It contains:

- a greeting with your display name;
- a **daily study summary** with flashcards due, scheduled minutes, and your
  daily target;
- **weekly task completion** and quick actions;
- buttons to **Upload document**, **Ask StudyX**, open the planner, or review
  flashcards;
- recent activity and quick links.

For a new account, the summary reads “Your schedule is clear” and counters show
zero. This is an empty state, not an error. Use the sidebar (or the menu button
on narrow screens) to reach every page.

---

## 6. AI Study Assistant (chat)

![AI Study Assistant](assets/03-assistant.jpg)

1. Open **AI Study Assistant** in the sidebar.
2. Type a question in the message box, for example
   “Explain why the sky is blue.”
3. Press send.

The reply appears as a chat bubble. Below or beside it, StudyX shows the
detected **intent**, the **skill** that handled the request, and the
**provider**. With the default configuration the provider is `mock`, which
means the response is deterministic and no external model was called.

If the request cannot be completed with the current provider (for example,
asking for a quiz from a topic only), the assistant explains what to do instead
of inventing content. Empty messages are blocked before sending. If a request
fails, an error bubble with a retry action appears.

---

## 7. Homework Helper

![Homework Helper](assets/04-homework.jpg)

1. Open **Homework Helper**.
2. Enter the problem in the **Problem** field.
3. Optionally choose a subject and difficulty, and select explanation
   preferences.
4. Click **Explain this problem**.

The answer presents a step-by-step explanation and a final answer. The session
is saved and appears in recent homework sessions, so you can revisit it later.

---

## 8. AI Notes

![AI Notes](assets/05-notes.jpg)

1. Open **AI Notes**.
2. Paste lecture material or textbook text into the source field. The material
   must be long enough for meaningful notes (the form explains the minimum).
3. Optionally enter a title or topic.
4. Click **Generate notes**.
5. Review the structured output (summary, sections, key points).
6. Save the note. Saved notes appear in the list; open one to read or edit it.

Under the deterministic provider, notes are generated from the material you
paste. The system does not fabricate notes when no material is supplied.

---

## 9. Flashcards

![Flashcards](assets/06-flashcards.jpg)

1. Open **Flashcards**.
2. Click **New flashcard set**.
3. Provide study material and a set title, then generate.
4. Open the saved set.
5. Flip each card to reveal the answer, then record your recall rating.
6. The card's spaced-repetition box advances, and the next review date is
   scheduled.

Sets and cards persist across sessions. Deleting a set removes its cards.

---

## 10. Test Preparation

![Test Preparation](assets/07-test-prep.jpg)

1. Open **Test Preparation**.
2. Enter or paste study material (at least 80 characters) or select a subject
   where offered.
3. Generate the quiz.
4. Answer the multiple-choice and true/false questions.
5. Submit the quiz.

StudyX grades the attempt, shows your score, marks correct answers, and adds
the attempt to **History**. The result also contributes to Progress Analysis.
Generating a quiz from a topic alone requires a real LLM provider; with the
mock provider the page explains that material must be pasted.

---

## 11. Study Planner

![Study Planner](assets/08-planner.jpg)

1. Open **Study Planner**.
2. Click **Create study plan**.
3. Enter your goal, available study time, and exam date.
4. Generate the plan.

The planner displays a week view with daily tasks. Use the checkbox to complete
a task or the delete action to remove it. Completion counts feed the dashboard
and progress analytics.

---

## 12. Progress Analysis

![Progress Analysis](assets/09-progress.jpg)

Open **Progress Analysis** to see:

- average quiz score;
- quiz performance over time;
- study activity;
- topic mastery;
- strong and weak topics.

The page uses your actual quiz attempts and completed tasks. For a brand-new
account the sections show zero or an empty state until you generate and answer
a quiz.

---

## 13. Documents

![My Documents](assets/10-documents.jpg)

1. Open **My Documents**.
2. Click **Upload document** and choose a PDF, TXT, or MD file no larger than
   20 MB.
3. After upload, the document appears in the list with its course tag and
   metadata.
4. Use the search box to filter by file name, course, or topic tag.
5. Use the download action to retrieve the original file.
6. Use the delete action to remove it.

Deleting a document removes both its metadata and its stored file. Other
students cannot see or download your documents.

---

## 14. Settings, memory, and personalisation

![Settings](assets/11-settings.jpg)

The Settings page contains your profile and the **Personalization & Memory**
card.

1. Update your display name or profile details and save.
2. Use the personalization toggle to enable or disable memory use.
3. Click **Add memory** to save a preference, goal, or study context, for
   example “I prefer concise explanations with examples.”
4. Edit or delete a saved memory from the list.

When personalization is enabled, relevant memories are used in responses and
the assistant reports that a memory was used. When it is disabled, no memories
are injected. Memories are private to your account. StudyX rejects memory
content that looks like a password, API key, or token, and content that tries
to override system instructions.

---

## 15. Harness Dashboard (administrators)

![Harness Dashboard](assets/12-harness.jpg)

The Harness page evaluates the AI agent against real application components. It
is intended for the developer, instructor, or administrator.

1. Log in with an account allowed to run evaluations. By default this is the
   first registered account, or the accounts listed in `HARNESS_ADMIN_EMAILS`.
2. Open **Harness**.
3. Click **Run all scenarios** or choose a category: Routing, Skills, Tools,
   Memory, Security, Output, or Regression.
4. Wait for the run to complete. The page polls the backend and updates the
   totals, pass rate, failed and skipped counts, category summaries, and
   scenario rows.
5. Open a scenario to read its assertions and failure details.
6. Download the JSON or Markdown report from the API endpoint if needed.

The screenshot shows a real routing run: 10 scenarios executed, 10 passed, a
pass rate of 100%, and the run id `harness-20261205T163130Z-471`.

If you are not an authorised evaluator, the run controls are rejected with a
403 response; you may still read existing run summaries as an authenticated
user. The harness never reads or modifies your study data: it runs against an
isolated temporary database.

---

## 16. Common questions

**Why does the assistant say `provider: mock`?**
No real LLM key is configured. The mock provider is deterministic and safe for
demos. The administrator can configure an OpenAI-compatible provider.

**Why can't I generate a quiz from a topic only?**
With the mock provider there is no model to write questions from a topic. Paste
at least 80 characters of material, or configure a real provider.

**Why is web search unavailable?**
It requires a search provider and API key. StudyX reports it as unavailable
rather than pretending it worked.

**Where is my data stored?**
In the local SQLite database under `backend/data/`, plus uploaded files under
the configured upload directory. Nothing is sent to an external service unless
a real provider is configured.

**How do I reset the demo?**
Stop the backend, back up and remove the database file, then restart. The tables
are recreated. For a demo, use a separate database as described in the
installation guide rather than deleting real work.
