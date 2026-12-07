# StudyX Frontend — Test Cases (Step 7)

Runner: Vitest 2.1.8 · jsdom 25 · React Testing Library 16 · `@testing-library/jest-dom`.
Command: `cd frontend && npm test` (alias of `vitest run`).

Global setup (`src/test/setup.ts`):
- loads `jest-dom` matchers;
- stubs `ResizeObserver`, `matchMedia`, `scrollIntoView`, `scrollTo` for jsdom;
- sets `asyncUtilTimeout` to 5000 ms for cold Recharts transforms;
- replaces the Axios adapter with an immediate rejection so no real network
  request can leak out of a test;
- clears `localStorage` and unmounts React trees after each test.

Fixtures (`src/test/fixtures.ts`): a real-shaped `UserProfile`, empty/populated
dashboard overviews, document, flashcard set/detail, quiz/detail and attempt.

---

## 1. `src/test/app.test.tsx` — shell, auth gate, navigation, responsive (6)

| ID | Case | Steps | Expected |
|---|---|---|---|
| APP-01 | Unauthenticated redirect | Render `/dashboard` without token | Login screen with “Welcome back”, Email/Password fields |
| APP-02 | Session restore | Token in storage, mocked `getProfile` | Profile fetched; authenticated shell + sidebar render; degraded dashboard warns |
| APP-03 | Sidebar navigation | Click each of 8 nav links, then Progress Analysis | Each target page marker renders (`How can StudyX help…`, `Describe your homework problem`, `Create notes`, `New flashcard set`, `Generate a quiz`, `Create study plan`, `Upload document`, `Edit profile`, Progress heading) |
| APP-04 | Mobile drawer | Click “Open navigation” then “Close navigation” | Two `Main navigation` landmarks while open, one after close |
| APP-05 | Desktop collapse | Click “Collapse sidebar” | “Expand sidebar” appears, nav labels disappear, `studyx.sidebar.collapsed=true` persisted |
| APP-06 | Unknown route | Render `/this-page-does-not-exist` authenticated | 404 “This page does not exist” |

## 2. `src/test/login.test.tsx` — login/registration validation (4)

| ID | Case | Steps | Expected |
|---|---|---|---|
| AUTH-01 | Required + format validation | Submit empty; then invalid email and 3-char password | Inline errors; `login` never called |
| AUTH-02 | Successful sign-in | Valid credentials, mocked token/profile | `login` called with payload; token stored; dashboard greeting shown |
| AUTH-03 | Backend auth error | `login` rejects with 401 `detail` | Error alert shows “Invalid email or password.”; no token stored |
| AUTH-04 | Password confirmation | Register with mismatched passwords | “Passwords do not match.”; `register` not called |

## 3. `src/test/assistant.test.tsx` — AI chat (4)

| ID | Case | Steps | Expected |
|---|---|---|---|
| CHAT-01 | Empty message prevention | Type whitespace | Send button disabled; `agentService.chat` not called |
| CHAT-02 | Send + metadata | Type question, click Send | Call payload contains message; response text, intent, skill, tool, mock-provider warning and backend warning render |
| CHAT-03 | Agent failure | Mock rejection “Agent service exploded” | Error bubble plus Retry button |
| CHAT-04 | Clear conversation | Send, then Clear conversation | Empty-state prompt returns; old answer removed |

## 4. `src/test/dashboard.test.tsx` — dashboard data states (3)

| ID | Case | Steps | Expected |
|---|---|---|---|
| DASH-01 | Real statistics | Mock overview with 3 documents, 12 cards, 80% score, 2 tasks | Stat labels/values, pending task title, weekly hint render |
| DASH-02 | Empty workspace | Empty overview | “Your workspace is empty”, no-activity/no-task/no-recent empty states |
| DASH-03 | Partial failure | Overview with one error message | Non-blocking warning alert listing the failed source |

## 5. `src/test/flashcards.test.tsx` — flashcard interactions (3)

| ID | Case | Steps | Expected |
|---|---|---|---|
| FC-01 | Study flow | Open set, reveal answer, Next, “I knew this” | Front/back swap, second card shown, `review(12, true)` called, success toast |
| FC-02 | Empty library | Empty set list | “No flashcard sets yet” + create actions |
| FC-03 | Generation validation | Open modal, Generate with no source | “Paste at least 20 characters…” error |

## 6. `src/test/quiz.test.tsx` — quiz runner (3)

| ID | Case | Steps | Expected |
|---|---|---|---|
| QUIZ-01 | Full attempt | Start quiz, choose MCQ + True, submit | Payload `{answers:{0:'0',1:'true'}}`, 100% score, 2/2 correct, explainer rendered |
| QUIZ-02 | History | Open History tab | Attempt row `#91` and score badge render |
| QUIZ-03 | Generation validation | Open modal, Generate empty | “Paste at least 20 characters of material or provide a topic.” |

## 7. `src/test/documents.test.tsx` — documents (4)

| ID | Case | Steps | Expected |
|---|---|---|---|
| DOC-01 | Empty state + types | Open page and upload modal | Empty state; supported types note |
| DOC-02 | Unsupported file | Inject `.exe` into file input | Validation error; upload API not called; modal submit disabled |
| DOC-03 | List failure | Mock rejection | ErrorState message + “Try again” |
| DOC-04 | Search filter | One document, type `zzz` | Document disappears from the filtered list |

## 8. `src/test/api-errors.test.tsx` — HTTP layer (4)

| ID | Case | Steps | Expected |
|---|---|---|---|
| API-01 | Error extraction | 403 envelope, generic Error, unknown | Detail text, `Error.message`, fallback string |
| API-02 | Validation arrays | 422 `detail: [{msg}, {msg}]` | Messages joined with `; ` |
| API-03 | 401 handling | Token present, adapter returns 401 | Token cleared, `studyx:unauthorized` event fired once |
| API-04 | Auth header | Token present, adapter captures headers | `Authorization: Bearer abc123` |

---

## Coverage summary

| Area | Cases |
|---|---|
| Rendering / routing / layout | 6 |
| Authentication & validation | 8 |
| Dashboard | 3 |
| AI chat | 4 |
| Flashcards | 3 |
| Quizzes | 3 |
| Documents | 4 |
| HTTP client / interceptors | 4 |
| **Total** | **31** |

Not covered by automated jsdom tests (verified manually or by the browser
agent): actual LLM/network round-trips, PDF text extraction quality, real
viewport breakpoints, drag-and-drop upload, and Recharts pixel rendering.
