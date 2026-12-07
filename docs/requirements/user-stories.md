# User Stories and Use Cases

## Conventions

- **US-{id}**: User Story identifier, following the "As a … I want … so that …" template
- **Primary Actor**: University undergraduate student
- **Priority**: Must / Should / Nice

---

## Group 1 – Document Management (Foundation for All Other Features)

### US-DM-01 – Upload my study materials
> As a **student**, I want to **drag and drop my PDF lecture slides into StudyX**, so that **all my course materials are in one place and ready for AI processing**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Drop zone accepts PDF, .txt, .md
> - File appears in the document list with course tag
> - Uploading a second file does not overwrite the first

### US-DM-02 – Organize documents by course and topic
> As a **student**, I want to **tag each uploaded document with a course name and have StudyX suggest a topic tag**, so that **I can find materials quickly later**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Document detail view shows editable course field
> - AI-generated topic tag is shown and can be manually edited
> - Documents can be filtered by course

### US-DM-03 – Delete documents I no longer need
> As a **student**, I want to **delete an old syllabus**, so that **my document list stays manageable**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Delete button exists on each document row
> - Confirmation dialog appears before deletion
> - Associated notes/flashcards are also removed (or re-parented)

---

## Group 2 – AI Notes Generator

### US-NT-01 – Turn my 100-page textbook chapter into notes
> As a **student**, I want to **select a chapter PDF and click "Generate Notes"**, so that **I get a clean, concise outline I can study from instead of re-reading 100 pages**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Notes appear within ~15 seconds for a typical chapter
> - Notes have hierarchical headings
> - Key terms are bolded or highlighted

### US-NT-02 – Choose how detailed my notes should be
> As a **student**, I want to **choose between concise summary, detailed outline, and exam-focused notes**, so that **I can match the output to what I need right now**.
>
> Priority: **Should**

### US-NT-03 – Edit the AI's notes to add my own thoughts
> As a **student**, I want to **type directly into the generated notes**, so that **I can add my own insights and StudyX remembers them for next time**.
>
> Priority: **Should**

---

## Group 3 – AI Homework Helper

### US-HW-01 – Get unstuck on a calculus problem at 2 a.m.
> As a **student stuck on homework at 2 a.m.**, I want to **type "find the derivative of f(x) = x³ + 2x - 1" and get a step-by-step solution**, so that **I can learn how to solve it rather than just getting an answer**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Response shows ≥ 3 labeled steps
> - Final answer is clearly separated from reasoning
> - Disclaimer is visible

### US-HW-02 – Ask "can you explain step 2 again?"
> As a **student who gets step 1 but is confused by step 2**, I want to **click "explain step 2 in simpler terms"**, so that **I don't have to re-type the whole problem**.
>
> Priority: **Should**

---

## Group 4 – Flashcard Generator and Study Mode

### US-FC-01 – Convert my notes into flashcards
> As a **student**, I want to **select my "Chapter 3 Notes" and generate 20 flashcards**, so that **I can do active recall instead of passive re-reading**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - 20 flashcards are created
> - Mix of Q/A and cloze-deletion types
> - Flashcards are stored in the Memory Manager

### US-FC-02 – Review flashcards and mark how well I knew each one
> As a **student**, I want to **flip through my flashcards and tap "I remembered" or "I forgot"**, so that **StudyX schedules the forgotten ones for sooner review**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Card flip animation works
> - Two rating buttons present
> - SRS interval updated in database after each rating

---

## Group 5 – Test Preparation

### US-TP-01 – Generate a practice quiz before the midterm
> As a **student**, I want to **generate a 20-question multiple-choice quiz from my Chapter 1–5 notes**, so that **I can test myself before the real midterm**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - 20 questions generated
> - Each question has 4 options
> - Submitting shows score per question + overall %
> - Each question has an explainer

### US-TP-02 – Practice only my weak topics
> As a **student**, I want to **generate a quiz that focuses on topics where my mastery is below 60%**, so that **I spend my limited study time efficiently**.
>
> Priority: **Should**

---

## Group 6 – AI Tutor

### US-TU-01 – Have an open-ended conversation about a concept
> As a **student prepping for finals**, I want to **chat with a tutor agent and ask "can you walk me through dynamic programming?"**, so that **I can ask follow-up questions in a natural dialogue rather than filling out a form**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Chat interface preserves conversation history
> - Tutor references relevant prior notes (from Memory Manager)
> - Responses include at least one Socratic follow-up question

### US-TU-02 – Say "explain simpler" when I don't get it
> As a **student**, I want to **type "explain that like I'm in high school"**, so that **the tutor adjusts its explanation without me starting a new conversation**.
>
> Priority: **Should**

---

## Group 7 – Personalized Study Planner

### US-SP-01 – Enter my exam schedule and get a daily plan
> As a **student with 3 exams in 2 weeks**, I want to **enter each exam date and difficulty**, so that **StudyX tells me exactly what to study each day to be ready**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Daily plan card shows top 3 tasks
> - Tasks prioritize closer/harder exams
> - Daily hour limit configurable

### US-SP-02 – Mark tasks done and let the planner adapt
> As a **student**, I want to **tap "done" on a daily task**, so that **StudyX reschedules remaining tasks if I fall behind**.
>
> Priority: **Should**

---

## Group 8 – Progress Analysis

### US-PA-01 – See a dashboard of my topic mastery
> As a **student 1 week before finals**, I want to **see a dashboard with charts of my mastery per topic and flashcard retention**, so that **I can decide where to invest my last-minute time**.
>
> Priority: **Must**
>
> Acceptance triggers:
> - Dashboard loads within 2 seconds
> - At least 3 charts present (topic mastery, retention, quiz trend)
> - Weak topics highlighted with a warning color

### US-PA-02 – Drill down into one course
> As a **student focusing on just one class**, I want to **filter the dashboard to only show "CS201" data**, so that **I don't get distracted by other courses**.
>
> Priority: **Should**

---

## Use Case Diagram (Textual)

```
Student ──► Document Management (upload, tag, search, delete)
Student ──► AI Notes Generator  (select doc → choose style → generate → edit)
Student ──► Flashcard Generator (select doc/note → set count → generate → study)
Student ──► Test Preparation    (select scope → set count/difficulty → take quiz → review)
Student ──► AI Tutor            (open chat → ask → follow-up → close/reopen)
Student ──► Study Planner       (enter exams → generate plan → complete tasks → regenerate)
Student ──► Progress Analysis   (view dashboard → filter → identify weak areas)
Student ──► Homework Helper     (enter problem → get steps → ask follow-up → save)

Each of the above ──► Agent Orchestrator ──► Skill Registry ──► Tool Registry
                                              │
                                              └──► Memory Manager (read/write context)
                                              └──► Prompt Manager (compose prompts)
                                              └──► LLM Provider (generate response)
```
