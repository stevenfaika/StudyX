# StudyX Frontend — UI Component Design (Step 7)

## 1. Design language

- **Mood:** academic SaaS dashboard — calm, structured, trustworthy.
- **Palette:** white / slate-50 surfaces; indigo-to-violet brand gradient;
  deep indigo sidebar (`bg-sidebar-gradient`); semantic emerald/amber/rose
  states.
- **Typography:** Inter (Google Fonts), bold tracking-tight headings, 12–14 px
  body copy, uppercase 10–11 px metadata labels.
- **Shape & depth:** 12–24 px radii, `shadow-card` for surfaces, `shadow-glow`
  only for primary CTAs and brand marks.
- **Spacing:** 4/5/6-unit rhythm; 20–28 px card padding; 24 px page sections.
- **Motion:** short fade/pop-in for menus, modals, messages; no decorative
  animation loops (only loading indicators).

## 2. Layout components

| Component | Responsibility |
|---|---|
| `layouts/AppLayout` | Fixed desktop sidebar (collapsible, width persisted), mobile drawer with backdrop, sticky topbar, `<Outlet/>`, max-width content area |
| `components/layout/Sidebar` | Brand mark, 10 nav links with Lucide icons, student mini-profile, logout, collapse/expand control, mobile variant |
| `components/layout/Topbar` | Page title, document search (routes to `/documents?q=`), notification popover (today's planner tasks), profile menu (profile/settings/logout), mobile menu button |
| `components/layout/ProtectedRoute` | Auth gate with branded loading screen and redirect |
| `components/layout/Avatar` | Initials avatar with brand gradient |

Responsive breakpoints: single column → `sm` two columns → `lg` persistent
sidebar → `xl` denser grids (5 stat cards, 7-day week grid becomes multi-column).
The mobile drawer is the only navigation below `lg`.

## 3. Primitive components (`components/ui`)

| Component | Props (essential) | Notes |
|---|---|---|
| `Button` | `variant` (primary/secondary/ghost/danger/subtle), `size`, `loading`, `leftIcon`, `rightIcon`, `fullWidth` | Disabled while loading; amber/rose reserved for destructive actions |
| `Card` / `CardHeader` | `title`, `description`, `actions`, `className` | Rounded surface with optional header row |
| `Field`, `Input`, `Textarea`, `Select` | `label`, `hint`, `error`, `required`, `invalid` | `forwardRef` so React Hook Form can register; `aria-invalid` and `role="alert"` errors |
| `Badge` | `tone` (neutral/primary/success/warning/danger/info) | Metadata chips, provider/intent badges |
| `Alert` | `tone`, `title`, `onDismiss` | Inline error/info/warning; dismissible |
| `Modal` | `open`, `title`, `description`, `footer`, `size` | Portal, Escape/backdrop close, scroll lock, labelled dialog |
| `Tabs` | `items`, `value`, `onChange` | `role="tablist"` / `aria-selected` |
| `Pagination` | `page`, `totalPages`, `onChange` | Hidden when one page |
| `ProgressBar` | `value`, `max`, `label`, `showValue`, `tone`, `size` | `role="progressbar"` with ARIA range |
| `StatCard` | `label`, `value`, `hint`, `icon`, `tone`, `loading` | Skeleton while loading; uses real values only |
| `EmptyState` | `icon`, `title`, `description`, `action` | Used for zero rows and “insufficient data” |
| `ErrorState` | `message`, `onRetry` | Standard failure surface with retry |
| `Spinner` / `PageLoader` / `Skeleton` | `className`, `label` | Loading states |
| `PageHeader` | `eyebrow`, `title`, `subtitle`, `actions` | Consistent page intro |
| `MarkdownText` | `content`, `className` | Escaped React renderer for headings, bullets, bold, inline code |

## 4. Feature components

| Component | Responsibility |
|---|---|
| `features/agent/AgentMeta` | Displays intent, skill, provider, status, latency, tools, mock warning, backend warnings |
| `features/agent/AgentResultCard` | Answer surface: markdown body + `AgentMeta` |
| `features/documents/UploadDocumentModal` | Drag/drop + browse, client validation (extension, empty, 20 MB), course tag, upload progress, error alert |
| `features/flashcards/FlashcardViewer` | Flip on click/Space, ←/→ navigation, shuffle/reset, session counters, SRS review buttons, per-set progress |
| `features/quizzes/QuizRunner` | Question rendering by type, options JSON parsing, answer state, submit gating, score header, per-question review with correct answer + explainer, retake |

## 5. Page composition

| Page | Composed from |
|---|---|
| Login/Register | Brand panel, `Field`/`Input`, `Alert`, `Button`, RHF validation |
| Dashboard | Hero summary, `StatCard` grid, Recharts bar chart, `EmptyState`, activity/task lists, quick-action links |
| Assistant | Chat log (`role="log"`), bubbles, `AgentMeta`, composer (Enter/Shift+Enter), suggestion chips, retry |
| Homework | Form card (RHF), preference fieldset, loading/answer/empty panels |
| Notes | Generation card + saved-notes list with search; detail/edit `Modal`; Markdown rendering; delete confirmation |
| Flashcards | Set grid, generation modal, `FlashcardViewer` |
| Test Prep | `Tabs`, quiz cards, generation modal with question-type toggles, `QuizRunner`, history table |
| Planner | Summary cards, `Tabs` (week/today), 7-day task grid, status actions, plan modal |
| Progress | `StatCard`s, three Recharts visualisations, topic groups, AI recommendation card |
| Documents | Filter search bar, responsive document rows, metadata modal, delete modal, upload modal |
| Settings | Profile card, RHF profile form, appearance status, app/API/skills info, logout modal |

## 6. State patterns

1. **Loading:** skeletons for lists/cards; spinner buttons during mutations;
   page loader only while restoring auth.
2. **Empty:** `EmptyState` with a real next action (upload, generate, plan).
3. **Error:** inline `Alert` for mutations; `ErrorState` with retry for reads;
   dashboard shows partial data and a summarised warning.
4. **Success:** `ToastProvider` notifications for upload, generate, save,
   delete, review, plan creation, and grading.
5. **Prevention:** buttons are disabled when invalid (empty chat message,
   unanswered quiz, no file selected) — no silent failures.

## 7. Accessibility

- Every icon-only control has `aria-label` or visible text.
- Form fields are explicitly associated through `htmlFor`/`id`; errors use
  `role="alert"` and `aria-invalid`.
- Modals expose `role="dialog"`, `aria-modal`, labelled title, Escape and
  backdrop close; focus is not trapped programmatically but background scroll is
  locked.
- Chat log uses `aria-live="polite"`; loading uses `role="status"`.
- Colour is never the only signal: correctness also uses icons and text.
- Contrast: slate-700 text on white/slate-50; white text on indigo gradients;
  semantic tones use dark-on-light badge pairs.

## 8. Responsive rules

- Sidebar hidden below `lg`; hamburger opens a 280 px drawer with backdrop.
- Desktop sidebar collapse hides labels but keeps icon links with `title`
  tooltips; state persists in `localStorage`.
- Tables become stacked rows on mobile; grids collapse from 5/3/2 columns to 1.
- Charts use `ResponsiveContainer`; fixed heights prevent layout jumps.
- Long values truncate (`truncate`) with full values available in detail
  modals/tooltips.

## 9. Example usage

```tsx
<Card>
  <CardHeader title="Weekly learning activity" description="Real planner + attempt data." />
  <div className="px-3 pb-4 pt-5">
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={activity}>
        <XAxis dataKey="day" tickLine={false} axisLine={false} />
        <Bar dataKey="completed" fill="#6366f1" radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  </div>
</Card>
```

```tsx
<StatCard
  label="Average quiz score"
  value={attemptsTotal ? formatPercent(avg, 1) : '—'}
  hint={attemptsTotal ? `${attemptsTotal} attempts recorded` : 'No quiz attempts yet'}
  icon={BarChart3}
  tone="emerald"
  loading={loading}
/>
```
