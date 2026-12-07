# StudyX Final Quality Assurance Report (Step 11)

Date: 2026-12-06 (Asia/Shanghai)
Project: StudyX – AI-Powered Study Partner
Scope: complete system testing, debugging, and verification of Steps 1–10.
Verdict: **Ready for university demonstration, with the documented limitations
below. No known functional defect remains open.**

## 1. Overall status

| Dimension | Status | Evidence |
|---|---|---|
| Backend correctness | PASS | 206 backend tests passed; 64 live HTTP checks passed |
| Frontend correctness | PASS | 39 component tests; production build; 9-page live browser smoke test |
| AI agent behaviour | PASS | 10/10 intent cases; 6 skills; 9 tools; honest MockProvider labelling |
| Database integrity | PASS | 16 tables, no FK violations, no orphan rows |
| Security | PASS with hardening notes | See [security-test-report.md](security-test-report.md) |
| Harness engineering | PASS | 59 passed / 0 failed / 1 skipped; reports generated and preserved |
| Performance | Measured, acceptable for a demo | See [performance-test-report.md](performance-test-report.md) |
| End-to-end workflows A–I | PASS | See [system-test-results.md](system-test-results.md) |
| Documentation | Updated | Seven Step 11 documents + README |

## 2. Test coverage summary

| Suite / check | Count | Result |
|---|---:|---|
| Backend pytest | 206 | All passed |
| Step 8 live E2E | 40 | All passed |
| Step 9 memory E2E | 24 | All passed |
| Step 11 system probe | 31 | All passed |
| Harness scenarios | 60 | 59 passed, 1 skipped (web search unavailable) |
| Frontend Vitest | 39 | All passed |
| Frontend build | 1 | Success |
| Live browser pages | 9 | All rendered |
| Live browser workflows | 2 | Registration and harness run passed |
| Database integrity checks | 8 | All passed |

The skipped harness scenario is `web_search_reports_unavailable`. It is skipped
because no `WEB_SEARCH_PROVIDER`/key is configured; the tool reports itself as
unavailable rather than inventing results. Skipped scenarios are excluded from
the pass-rate denominator.

## 3. Defects discovered and fixed

| ID | Summary | Status |
|---|---|---|
| BUG-11-001 | Tool registry replaced an actionable `SkillUnavailableError` message with the exception class name | Fixed; regression test added |
| BUG-11-002 | The first fix attempt forwarded all `AgentError` messages (provider text leak); caught by the full suite | Fixed; suite re-run |

Details and verification are in [bug-fix-log.md](bug-fix-log.md).

No other functional defect was found by any suite, live probe, database check,
or browser session.

## 4. Remaining limitations (honest disclosure)

These are known, accepted constraints of the current implementation. They are
not hidden failures.

1. **Deterministic MockProvider is the default.** No real LLM API key is
   configured, so no test proves real-model answer quality. Every response and
   report is labelled `provider=mock`. Topic-only note/flashcard/quiz generation
   correctly refuses to fabricate content under MockProvider.
2. **Intent classification is rule-based, not an LLM.** It is deterministic and
   tested for all 9 intents plus an ambiguous input, but unusual phrasings may
   fall back to `general_question`.
3. **The harness checks structure, routing, persistence and security — not
   factual accuracy.** Human or LLM-judge evaluation is not implemented.
4. **Web search is unavailable** without a configured provider. The harness
   skips it and the UI/agent report the limitation rather than claiming success.
5. **Document-management search is metadata-only** (filename, course tag, topic
   tags). Content retrieval is handled by `DocumentSearchTool` over extracted
   chunks; there is no OCR for scanned PDFs and no vector/embedding search.
6. **Harness API status is in-memory for in-flight runs**, while completed
   reports persist as JSON/Markdown files. Restarting the process loses only
   queued/running status, not reports.
7. **Harness run results are readable by any authenticated user.** Execution is
   administrator-only, and reports contain no personal data. Tightening reads
   to administrators is recommended for shared deployments.
8. **Responsive behaviour is verified through jsdom component tests and CSS
   breakpoint review**, not on physical tablets/phones. The mobile drawer and
   layouts render correctly in the component tests; a real-device pass remains
   recommended.
9. **Development SQL echo** logs SQL statements and bound values locally when
   `APP_ENV=development`. It is off in production. The default `SECRET_KEY` must
   be replaced in any real deployment.
10. **No rate limiting, account lockout, or security headers.** These are
    deployment hardening items, listed in the security report.
11. **The live browser smoke test used port 5199**, because an unrelated
    listener on `[::1]:5173` returned 404 in this environment. CORS was
    explicitly configured for 5199 during the test.
12. **Conversation turns are not persisted as chat history.** The assistant is
    single-request; saved notes, flashcards, quizzes, plans, and memories are
    persisted.
13. **Performance numbers are local developer-machine measurements**, not
    benchmarks or service-level guarantees.

## 5. Accessibility and usability review

Checked and found acceptable:

- Form fields have associated labels or `aria-label` (assistant input, document
  search, memory toggle with `role="switch"` and `aria-checked`).
- Error messages are readable, in plain language, and surfaced next to the
  relevant action (alerts, field errors, toasts).
- Loading indicators (spinners/skeletons) and empty states exist on all data
  pages, verified in the live browser.
- Navigation is consistent; every page has a clear heading and eyebrow.
- Buttons use native elements and are keyboard reachable; the sidebar collapses
  on desktop and becomes a drawer on mobile.
- The light theme uses a consistent slate/primary palette with readable
  contrast; the unimplemented dark theme is labelled as such instead of being a
  dead toggle.

Usability improvement made in Step 11: the quiz-generation failure now explains
what to do (paste 80+ characters) instead of showing an exception class name.

## 6. Readiness for demonstration

### Demo checklist (verified)

1. Start the backend (`uvicorn app.main:app --port 8000`).
2. Start the frontend (`npm run dev`) and open the printed URL.
3. Register a new student account and land on the dashboard.
4. Ask the assistant a homework question; the `homework_helper` skill responds.
5. Generate notes from pasted material; save and reopen them.
6. Generate flashcards and review one card.
7. Generate a quiz, answer it, and see the score and history.
8. Create a study plan and complete a task.
9. View progress analysis after the quiz attempt.
10. Upload a document, search for it by name, and delete it.
11. Open Settings, enable/disable personalization, add and delete a memory.
12. Log in as the bootstrap administrator and open `/harness`; run a category
    and show the real results and report.

### Demo cautions

- Do not claim that a real LLM is answering; say “deterministic mock provider by
  default, configurable to an OpenAI-compatible provider”.
- Do not claim web search works unless a provider is configured.
- Mention that the harness proves routing, structure, persistence and security,
  not factual accuracy.
- For a shared demo machine, set `HARNESS_ADMIN_EMAILS` to the presenter's
  account and replace `SECRET_KEY`.

## 7. Final verification commands

```bash
# Backend
cd backend
python -m pytest -q
python -m app.harness.runner --suite all

# Live E2E (requires a running backend on 8124 with a dedicated database)
python tests/e2e_step8.py
python tests/e2e_memory.py

# Frontend
cd frontend
npm test -- --run
npm run build
```

Last execution results: backend 206 passed; harness 59 passed / 0 failed /
1 skipped; E2E 40 + 24 checks passed; frontend 39 passed; build success.

## 8. Sign-off

Step 11 is complete. All planned test levels were executed, one genuine
usability defect was fixed with regression coverage, one regression introduced
during that fix was caught and corrected, and the remaining limitations are
documented above. The project is suitable for a university final-year
demonstration and for further development with a real LLM provider.

Prepared by: StudyX project author (with automated test tooling)
Date: 2026-12-06
