# Non-Functional Requirements

## 1. Usability

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-U-01 | A new user shall be able to complete their first core task (ask a homework question or upload a document) within **3 minutes** of opening the application for the first time. | Timed usability test with ≥5 test subjects. |
| NFR-U-02 | The UI shall use **consistent navigation patterns** across all pages (sidebar or top nav, common button styles, consistent icon usage). | Visual inspection; CSS component library usage (Tailwind + Lucide). |
| NFR-U-03 | All AI-generated content shall carry a visible **disclaimer** that the output may be inaccurate. | Automated check that disclaimer component renders on every AI response surface. |
| NFR-U-04 | The application shall support keyboard navigation for all primary workflows (tab index, Enter to submit, Escape to cancel). | Manual walkthrough + axe or similar accessibility audit. |
| NFR-U-05 | The interface shall remain **usable at 1024 × 768 pixels** (minimum common laptop resolution). | Resize browser window; no horizontal scrollbars on core pages. |

## 2. Security

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-S-01 | All user data (documents, notes, conversation history) shall be stored only in the local SQLite database on the student's machine — no data shall be sent to any third-party service beyond the LLM API endpoint the student explicitly configures. | Code review of all `requests.post` / HTTP client calls. |
| NFR-S-02 | Uploaded documents shall be validated for file type and size before processing (max 20 MB per file; only `.pdf`, `.txt`, `.md` accepted). | Validation logic in FastAPI upload endpoint; test with malicious file names/types. |
| NFR-S-03 | The application shall not execute any code embedded in uploaded documents (e.g., shell commands in filenames, JavaScript in HTML disguised as text). | Document parser shall be read-only; no dynamic evaluation of content. |
| NFR-S-04 | API keys (e.g., for OpenAI-compatible providers) shall be stored only in environment variables or a local `.env` file — never committed to version control. | `.gitignore` includes `.env`; secrets injected via `os.getenv()` or equivalent. |

## 3. Reliability

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-R-01 | The system shall handle LLM API failures gracefully — if a provider call times out or returns an error, the UI shall display a friendly "AI service temporarily unavailable" message rather than crashing. | Simulate API failure by pointing to a known-bad endpoint; observe UI behavior. |
| NFR-R-02 | If the SQLite database file is missing or corrupted on startup, the system shall create a fresh database with an informative message rather than throwing an unhandled exception. | Rename/move the `.db` file; restart the app. |
| NFR-R-03 | All async operations (AI generation, document parsing) shall provide a visible loading state that auto-dismisses on completion or error. | Manually trigger slow operations; confirm spinner/skeleton is shown. |
| NFR-R-04 | The application shall recover gracefully from a browser refresh — in-progress work (note edits, flashcard session state) shall not be lost. | Edit notes, refresh browser, confirm content preserved via auto-save to backend. |

## 4. Performance

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-P-01 | Page load time for the main dashboard shall be under **2 seconds** on a typical laptop with a mid-range internet connection. | Chrome DevTools Network tab; Lighthouse performance score ≥ 80. |
| NFR-P-02 | Document parsing for a 50-page PDF shall complete within **15 seconds**. | Benchmark with a sample 50-page PDF; measure end-to-end from upload to parse-complete notification. |
| NFR-P-03 | Flashcard study session shall respond to card flip/navigation actions within **200 ms** (no perceptible lag). | Stopwatch-based test or frontend performance trace. |
| NFR-P-04 | The AI agent (mock provider) shall return a structured response to a simple intent classification request within **1 second**. | Automated benchmark in unit tests. |

## 5. Maintainability

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-M-01 | Backend code shall be organized into clear modules (`app/agents/`, `app/tools/`, `app/memory/`, `app/api/`) with a consistent import structure. | Directory structure audit; no cyclic imports detected by static analysis. |
| NFR-M-02 | All Pydantic models (request/response schemas) shall live in a dedicated `schemas/` or `models/` directory and be imported rather than redefined. | `grep` or `rg` for inline `BaseModel` subclasses outside the designated directory. |
| NFR-M-03 | Frontend shall separate concerns: UI components in `components/`, API client calls in `api/`, custom hooks in `hooks/`, state management in a single context or store. | Directory audit. |
| NFR-M-04 | Prompt templates shall be stored outside of Python files (e.g., `.md` or `.txt` files in `app/prompts/`) so they can be revised without changing code. | Confirm no multi-line prompt strings are hardcoded in `.py` files. |

## 6. Compatibility

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-C-01 | The application shall run on Windows 10/11 and macOS 13+ without platform-specific code changes. | Test on one Windows and one macOS machine. |
| NFR-C-02 | The frontend shall render correctly on the two most recent versions of Chrome, Edge, and Firefox. | BrowserStack or manual testing on each browser. |
| NFR-C-03 | The backend shall run on Python 3.11 or 3.12. | `python --version` check; CI matrix if CI is configured. |

## 7. Accessibility

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-A-01 | Color contrast between text and background shall meet WCAG AA minimum (4.5:1 for normal text, 3:1 for large text). | axe DevTools automated scan. |
| NFR-A-02 | All interactive elements shall have accessible names (aria-label or inner text). | axe scan + manual inspection. |

## 8. Privacy and Ethics

| ID | Requirement | Verification |
|----|-------------|-------------|
| NFR-E-01 | The application shall clearly state in the UI that it is an AI tool and that students are responsible for submitting their own work for graded assignments. | Landing page or homework-helper footer includes ethics statement. |
| NFR-E-02 | The application shall not generate content that impersonates a real person, writes full essays for submission, or helps with explicit academic dishonesty. | Prompt templates include anti-plagiarism guidance; content policy review. |
