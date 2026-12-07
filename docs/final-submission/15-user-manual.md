# 15. User Manual

## 15.1 About This Manual

StudyX is an AI-assisted study partner for university students. It combines a
document workspace, six study skills, a memory system that remembers the
student's preferences and weak topics, and a progress dashboard. This manual
walks through every page of the application in the order a new student would
meet it. The screenshots are real captures of the running system and are stored
in the `assets/` directory next to this file.

The assistant is configured with a deterministic mock provider by default. It
demonstrates the full request pipeline and produces reproducible output without
a network connection, but it is not a real language model. The interface labels
this explicitly, and requests that require genuine generation ask for study
material rather than inventing content.

## 15.2 Installing and Starting

Detailed instructions are in the installation chapter. In brief, the backend and
frontend are started in two terminals:

```bash
# Terminal 1 - backend
cd backend
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 - frontend
cd frontend
npm run dev
```

Then open `http://localhost:5173` in a browser. The backend health check is
available at `http://localhost:8000/api/health`, and the interactive API
documentation is at `http://localhost:8000/docs`.

## 15.3 Registering and Logging In

The entry screen offers registration and login. Registration accepts a display
name, an email address, and a password. The email must be unique, and a second
registration with the same address is rejected with a clear message. On success
the browser stores the session token and redirects to the dashboard.

![Registration screen](assets/01-register.jpg)

Existing students sign in with their email and password. An incorrect password
returns a single generic message that does not reveal whether the account
exists. When a previously valid token expires, the application returns to the
login screen instead of leaving the user on a broken page.

## 15.4 Dashboard

The dashboard is the landing page after authentication. It summarises the
student's current workload: review activity, recent quiz performance, topic
mastery, and the tasks scheduled for today. Each figure is derived from stored
records; when there is not enough data, the page shows an empty state rather
than a placeholder number.

![Dashboard](assets/02-dashboard.jpg)

The top bar provides document search and a profile menu. The sidebar is the main
navigation surface. On a narrow screen it becomes a drawer, and on a wide screen
it can be collapsed to give more room to the content.

## 15.5 AI Study Assistant

The assistant is an open-ended chat for questions that do not belong to a
specific workflow. A message such as "explain why the sky is blue" is classified
as a general question and answered by the tutor path. A message that refers to
an uploaded document is routed to the document question path.

![AI Study Assistant](assets/03-assistant.jpg)

Each reply shows which skill handled the request and, when memory was used, a
short indicator such as `Memory: N used`. The assistant does not persist
conversation turns as a chat history; what persists are the artefacts it
creates, such as notes, flashcards, quizzes, plans, and memories. If a request
fails, the page offers a retry rather than losing the typed message.

## 15.6 Homework Helper

The homework page accepts a problem statement and returns a step-by-step
explanation. The skill is designed to coach rather than simply supply an answer:
it states assumptions when the problem is ambiguous and can provide hints
before the full solution. For arithmetic steps it may call the calculator tool,
which evaluates expressions through a restricted syntax tree rather than
executing arbitrary code.

![Homework Helper](assets/04-homework.jpg)

Homework sessions are saved, so a student can return to the page and continue
working. The deterministic provider refuses to fabricate a solution when it
cannot reason about the problem, and says so.

## 15.7 AI Notes

The notes page turns study material into a structured outline. The student can
paste a passage or choose one of their uploaded documents, then generate notes.
In mock mode the result quotes the provided source and organises it under
headings, which keeps the output traceable to the material.

![AI Notes](assets/05-notes.jpg)

Generated notes appear in the notes list, where they can be reopened, edited,
and deleted. Notes whose source is a document retain that association. If no
material is supplied, the page explains that at least a short passage or an
uploaded document is required.

## 15.8 Flashcards

The flashcards page creates sets of question-and-answer cards from notes or
documents. A student chooses a difficulty and a count, and the cards are stored
as a named set. The set view lists the cards and starts a review session.

![Flashcards](assets/06-flashcards.jpg)

During review, a card is shown with its answer hidden until the student reveals
it. Marking the card advances its spaced-repetition box, and the next review is
scheduled according to that box. Sets and individual cards can be edited or
deleted. Generation from a topic alone requires a real model and is reported as
unavailable under the deterministic provider.

## 15.9 Test Preparation

Test preparation builds a practice quiz from study material. The quiz can
contain multiple-choice, true-or-false, and short-answer questions. Once
submitted, answers are graded automatically, a score is shown, and the attempt is
added to the history.

![Test Preparation](assets/07-test-prep.jpg)

Each attempt updates the student's topic mastery, which in turn feeds the
progress page and the planner. The history lists previous attempts with their
scores so that improvement can be checked over time. As with notes and
flashcards, generating a quiz from a topic alone needs a real model; without
one, the page asks for the study material.

## 15.10 Study Planner

The planner builds a day-by-day schedule from an exam or deadline, the available
study hours per day, and the student's known weak topics. The generated plan is
split into tasks with dates and durations, and the weekly view shows what is due.

![Study Planner](assets/08-planner.jpg)

Tasks can be marked complete and can be deleted. The planner respects a daily
time budget and does not create duplicate tasks for the same plan. The profile's
default daily study hours are used when the request does not specify a value.

## 15.11 Progress Analysis

The progress page aggregates real learning records. It reports average mastery,
average quiz score, the trend over recent attempts, and the topics that need the
most attention. Charts are built only from returned records, and the page states
plainly when there is not enough data to compute a meaningful result.

![Progress Analysis](assets/09-progress.jpg)

Progress improves as quizzes are attempted and flashcards are reviewed. The
analysis also accounts for saved learning preferences, so recommendations
reflect the student's stated goals rather than a generic average.

## 15.12 My Documents

The document page is the student's private library. Files with the extensions
PDF, plain text, and Markdown are accepted up to 20 MB. Upload stores the file
and its metadata; PDF text is extracted on demand, page by page, when a skill or
the document search tool needs the content. Scanned PDFs that contain no
extractable text are detected and reported rather than silently indexed.

![My Documents](assets/10-documents.jpg)

Documents can be searched by name, course tag, and topic tags, downloaded, and
deleted. Search on this page matches metadata; searching inside document content
is performed by the assistant's document tool when a question refers to a
document. Each student sees only their own files, and an attempt to open another
student's file is denied.

## 15.13 Settings and Personalization

The settings page manages the profile and the memory system. Personalization can
be switched on or off. When it is on, the assistant may use saved preferences,
academic context, and derived progress to tailor answers and plans. When it is
off, retrieval returns nothing immediately and the interface reflects that state.

![Settings and memory](assets/11-settings.jpg)

Saved memories are listed with their type and subject. A student can add, edit,
or delete an individual memory, or clear all memories after a confirmation step.
Duplicate entries are rejected, and content that looks like a secret or that
tries to override the system instructions is refused with an explanation. When
no memories exist, the list shows an empty state such as "No memories saved".

## 15.14 Harness Dashboard (Administrator)

The harness page is an evaluation dashboard for the project's automated test
suite. It shows the latest run, the pass rate over executed scenarios, the
per-category results, individual scenario details, any failures or skips, and a
list of recent reports. The page is driven by real API data and includes loading,
empty, and error states.

![Harness dashboard](assets/12-harness.jpg)

Execution is restricted to administrators. The administrator is defined by the
`HARNESS_ADMIN_EMAILS` configuration; when the list is empty, the earliest
registered account acts as the bootstrap administrator. A non-administrator
student receives an authorisation error when attempting to start a run. Reading
completed results is available to authenticated users by design, and reports
contain no personal data.

## 15.15 A Typical Study Session

A productive sequence is to upload the week's lecture material, generate notes
from it, turn the notes into flashcards, and build a quiz. The quiz attempt then
updates progress, and the planner can schedule the remaining revision around the
exam date. Asking the assistant a follow-up question uses the saved preferences
and weak topics, and the reply indicates how many memories were used. Everything
created along the way can be reopened from its own page.

## 15.16 Troubleshooting

- If the interface loads but data requests fail, confirm that the backend is
  running on port 8000 and that the frontend origin is listed in
  `FRONTEND_ORIGINS`.
- If the browser reports a cross-origin error, the frontend URL and the allowed
  origin probably differ, for example `localhost` versus `127.0.0.1`.
- If generation requests ask for material, this is expected with the mock
  provider; paste a passage or upload a document.
- If the assistant reports that web search is unavailable, no search provider
  is configured; this is an honest status, not a failure.
- If a PDF produces no text, it may be a scanned image; OCR is not implemented.

## 15.17 What to Expect from the Assistant

The assistant is honest about its configuration. Replies identify the active
provider, generation that requires a real model fails with an explanation, and
the interface never presents mock output as genuine academic advice. This
behaviour is intentional and is the reason the project can be demonstrated
without exposing an API key.
