# StudyX Live Demonstration Guide

**Duration:** 5–7 minutes
**Audience:** Instructor / evaluation panel
**Goal:** Demonstrate the working system using real data only.

> Read the "Before the demo" section completely. The most common demo failure is
> starting the backend against the wrong database or forgetting the
> administrator account.

---

## 1. Before the demo (5 minutes before)

### 1.1 Use a dedicated demo database

Do not demonstrate against your personal study data. From the `backend`
directory, start the server with a dedicated database file:

```powershell
cd D:\Trae\StudyX\backend
$env:DATABASE_URL="sqlite+aiosqlite:///./data/demo.db"
$env:HARNESS_ADMIN_EMAILS="demo.presenter@example.com"
python -m uvicorn app.main:app --port 8000
```

If `data/demo.db` does not exist, it is created automatically with all 16
tables.

### 1.2 Start the frontend

In a second terminal:

```powershell
cd D:\Trae\StudyX\frontend
npm run dev
```

Open the printed URL, normally `http://localhost:5173`.

### 1.3 Prepare the demo account

Register `demo.presenter@example.com` with a password you can type quickly. With
`HARNESS_ADMIN_EMAILS` set to this address, this account can run evaluations.
If you prefer the default bootstrap rule, leave the allow-list empty and
register this account first in a fresh database.

### 1.4 Copy-paste material

Keep this material in a text file for the notes, flashcards, and quiz steps:

```text
Photosynthesis is the process by which green plants, algae, and some bacteria
convert light energy into chemical energy. It takes place mainly in the
chloroplasts, where chlorophyll absorbs light. The process has two stages.
The light-dependent reactions occur in the thylakoid membranes and produce ATP
and NADPH while splitting water and releasing oxygen. The Calvin cycle occurs
in the stroma and uses ATP and NADPH to fix carbon dioxide into glucose.
Factors affecting the rate include light intensity, carbon dioxide
concentration, and temperature.
```

### 1.5 Pre-demo checklist

- Backend health endpoint responds (`/api/health`).
- Frontend loads and shows the login screen.
- You know the demo account password.
- The harness page opens and the account is authorised.
- Browser zoom is 100%; close unrelated tabs and notifications.
- Have the presentation open on a second display if possible.

---

## 2. Demonstration sequence

### Step 1 — Show the running backend (20 seconds)

**Click / do:** Switch briefly to the backend terminal or open
`http://localhost:8000/docs`.

**What should happen:** FastAPI's Swagger UI lists the endpoint groups.

**Explain:** “The backend is running with FastAPI. The API documentation is
generated from the same Pydantic models used in production, and the database was
created automatically on startup.”

**If it fails:** Check that the terminal shows “Application startup complete”.
If the port is busy, use `--port 8001` and update
`VITE_API_BASE_URL` in `frontend/.env.local`, then restart the frontend.

---

### Step 2 — Register or log in (25 seconds)

**Click / do:** On the auth screen, either log in with the demo account or open
**Create account** and register a new one.

**Enter:** Display name “Alex Chen”; email `demo.presenter@example.com`;
password `secret123` (or your prepared password).

**What should happen:** You are redirected to `/dashboard` and the sidebar shows
the display name.

**Explain:** “Registration creates the user and a profile row, hashes the
password with bcrypt, and returns a JWT. Protected pages require that token.”

**If it fails:** “Email already registered” means log in instead. A network
error means the backend is not running or the frontend API URL is wrong.

---

### Step 3 — Show the dashboard (25 seconds)

**Click / do:** Stay on **Dashboard**.

**What should happen:** The greeting, daily study summary, weekly task
completion, and quick actions are visible. For a new account, counters show
zero and the summary says the schedule is clear.

**Explain:** “This is an empty state, not an error. The dashboard composes data
from several modules: tasks, flashcards due, study activity, and progress. If
one source fails, the page degrades gracefully rather than going blank.”

---

### Step 4 — Homework assistance (50 seconds)

**Click / do:** Open **Homework Helper**. Enter:
“Solve 2x + 3 = 11 and explain each step.”

**What should happen:** A step-by-step explanation and final answer appear. The
session is saved.

**Explain:** “The orchestrator classifies this as `homework_help` and selects
HomeworkHelperSkill. The response is structured and the session is persisted, so
it can be revisited.”

**If it fails:** If the request times out, retry once. If it still fails, show
the AI Assistant page and explain the same pipeline; do not claim success.

---

### Step 5 — Generate AI notes (55 seconds)

**Click / do:** Open **AI Notes**. Paste the photosynthesis material from step
1.4. Enter a title such as “Photosynthesis”. Click **Generate notes**.

**What should happen:** Structured notes appear with key points. Save them; the
note appears in the saved list. Open it again.

**Explain:** “Notes require real source material. Under the deterministic mock
provider, the system extracts structure rather than inventing content. Saved
notes are editable and stored per user.”

**If it fails:** Make sure the material is long enough (the form states the
minimum). If generation is rejected, read the message aloud and explain that it
is a deliberate guard against fabricated content.

---

### Step 6 — Create and review flashcards (45 seconds)

**Click / do:** Open **Flashcards**, create a set from the same material, open
it, flip a card, and record a review.

**What should happen:** The card flips and the spaced-repetition box advances.

**Explain:** “Cards carry a spaced-repetition box and a next-review date. This
is the mechanism that addresses inefficient revision.”

**If it fails:** If no set was generated, show an existing set or explain the
material requirement. Do not present a hard-coded card as generated output.

---

### Step 7 — Generate a quiz and answer it (60 seconds)

**Click / do:** Open **Test Preparation**, paste the material (or use the
subject field where available), generate a quiz, answer the questions, and
submit.

**What should happen:** The score, correct answers, and explanations appear, and
the attempt is added to History.

**Explain:** “The quiz is graded on the server. The attempt updates progress
analytics, which we will see in the next step.”

**If it fails:** Topic-only generation requires a real LLM. Paste material
instead. If the quiz page shows no questions, say so and move on; do not invent
a score.

---

### Step 8 — Show the study planner (35 seconds)

**Click / do:** Open **Study Planner**, create a plan with a goal and an exam
date, then mark one task complete.

**What should happen:** A week view with daily tasks appears; completion updates.

**Explain:** “The planner converts a goal and a deadline into daily tasks. Task
completion feeds the dashboard and progress analytics.”

**If it fails:** If no plan appears, check that the goal and date were provided.
Show an existing plan if one is available.

---

### Step 9 — Show progress analysis (30 seconds)

**Click / do:** Open **Progress Analysis**.

**What should happen:** Average quiz score, quiz performance, study activity,
topic mastery, and strong/weak topics are visible. After step 7, the quiz data
should be non-zero.

**Explain:** “Progress is computed from real attempts and completed tasks, not
from sample data. A new account shows zero until it generates activity.”

---

### Step 10 — Upload and search a document (40 seconds)

**Click / do:** Open **My Documents**, upload a small PDF or TXT file, then use
the search box to filter by its name or course tag.

**What should happen:** The document appears with metadata; the search filters
the list. Delete it and confirm it disappears.

**Explain:** “Uploads are limited to PDF, TXT, and MD, capped at 20 MB, and
stored under a random name in the student's own directory. The search box
matches metadata; content search is handled by the document tool inside the
agent.”

**If it fails:** If the file is rejected, check its extension and size. Do not
upload a large video or an unsupported format.

---

### Step 11 — Show memory and personalization (40 seconds)

**Click / do:** Open **Settings**. Show the Personalization & Memory card.
Enable the toggle if it is off, add a memory such as “I prefer concise
explanations with examples”, then open the assistant and ask a relevant
question.

**What should happen:** The memory appears in the list. In the assistant
response metadata, `memories_used` reports that a memory was used.

**Explain:** “Personalization is opt-in. Memories are private to this account,
and the API rejects secret-like content and instruction overrides. Disabling the
toggle stops memory injection.”

**If it fails:** If the response does not show memory metadata, verify the
toggle is on and the memory is relevant. Do not claim retrieval if the
metadata says zero.

---

### Step 12 — Run the harness and show a report (60 seconds)

**Click / do:** Open **Harness**. Click **Routing** (or **Run all scenarios** if
time permits). Wait for completion.

**What should happen:** The dashboard shows totals, a 100% pass rate for the
routing category, category summaries, and scenario rows. The status badge reads
“completed”.

**Explain:** “This run executed the real orchestrator and routing scenarios
against an isolated temporary database. It is not a sample result. The full
suite has 60 scenarios: 59 pass, 0 fail, and 1 skip because web search is not
configured. Skipped scenarios are excluded from the pass rate.”

**If it fails:** A 403 means the account is not authorised. Restart the backend
with `HARNESS_ADMIN_EMAILS` set to the demo email, or use the first registered
account in a fresh database. If the run stays queued, check the backend
terminal for errors.

---

## 3. Closing the demonstration (20 seconds)

Summarise: “This was a real run against the real backend. The default provider
is deterministic, so the answers are reproducible; the provider boundary allows
a real model to be configured later. All test evidence and limitations are in
the final report.”

---

## 4. Fallback plan if a provider is unavailable

- **No real LLM key:** this is the default; all demonstrated flows still work
  except topic-only generation. Explain that the mock provider is deliberate.
- **Web search unavailable:** do not demonstrate it as working. Show the
  harness skip and explain the reason.
- **A generation step fails:** read the on-screen message, explain the guard,
  and move to the next module. Do not fabricate a result.
- **Frontend cannot reach the backend:** verify the backend port and
  `frontend/.env.local`, then restart the frontend.
- **Port conflict:** use 8001 for the backend and update the frontend API URL;
  use `--port 5174` for the frontend if 5173 is occupied.

---

## 5. Timing plan

| Segment | Steps | Time |
|---|---|---|
| Setup and dashboard | 1–3 | 0:55 |
| Homework and notes | 4–5 | 1:20 |
| Flashcards and quiz | 6–7 | 1:20 |
| Planner, progress, documents | 8–10 | 1:25 |
| Memory and harness | 11–12 | 1:20 |
| **Total** | | **≈ 6:20** |

For a strict 5-minute demo, present steps 2, 4, 5, 7, and 12, and describe the
others with slides 11–15.
