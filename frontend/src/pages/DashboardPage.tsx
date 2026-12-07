import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Brain,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  Clock,
  FileText,
  Flame,
  Layers,
  MessageSquare,
  Sparkles,
  StickyNote,
  Upload,
  Zap,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Card, CardHeader } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { PageHeader } from '@/components/ui/PageHeader';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { StatCard } from '@/components/ui/StatCard';
import { useAuth } from '@/context/AuthContext';
import { dashboardService } from '@/services/dashboard.service';
import { useAsync } from '@/hooks/useAsync';
import { cn } from '@/utils/cn';
import { formatPercent, formatRelative, weekdayShort } from '@/utils/format';

const QUICK_ACTIONS: Array<{
  label: string;
  description: string;
  to: string;
  icon: LucideIcon;
  tone: string;
}> = [
  {
    label: 'Ask AI',
    description: 'Open the study assistant',
    to: '/assistant',
    icon: MessageSquare,
    tone: 'bg-primary-50 text-primary-600 ring-primary-100',
  },
  {
    label: 'Generate Notes',
    description: 'Turn material into notes',
    to: '/notes',
    icon: StickyNote,
    tone: 'bg-violet-50 text-violet-600 ring-violet-100',
  },
  {
    label: 'Create Flashcards',
    description: 'Build a review deck',
    to: '/flashcards',
    icon: Layers,
    tone: 'bg-sky-50 text-sky-600 ring-sky-100',
  },
  {
    label: 'Start a Practice Test',
    description: 'Generate a quiz',
    to: '/test-prep',
    icon: ClipboardList,
    tone: 'bg-emerald-50 text-emerald-600 ring-emerald-100',
  },
  {
    label: 'Create Study Plan',
    description: 'Schedule your week',
    to: '/planner',
    icon: CalendarDays,
    tone: 'bg-amber-50 text-amber-600 ring-amber-100',
  },
];

function localIsoDate(date: Date): string {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 10);
}

function greeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

export function DashboardPage() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useAsync(() => dashboardService.getOverview(), []);

  const firstName = (user?.user?.display_name || '').split(' ')[0] || 'student';

  if (error && !data) {
    return (
      <div>
        <PageHeader title="Dashboard" subtitle="Your daily study overview." />
        <ErrorState message={error} onRetry={reload} title="Dashboard unavailable" />
      </div>
    );
  }

  const documentsTotal = data?.documents?.meta.total ?? 0;
  const notesTotal = data?.notes?.meta.total ?? 0;
  const sets = data?.flashcardSets?.items ?? [];
  const setsTotal = data?.flashcardSets?.meta.total ?? 0;
  const totalCards = sets.reduce((sum, set) => sum + (set.card_count || 0), 0);
  const dueCards = data?.dueCards ?? [];
  const attempts = data?.attempts?.items ?? [];
  const attemptsTotal = data?.attempts?.meta.total ?? 0;
  const week = data?.week ?? {};
  const weekDays = Object.keys(week).sort();
  const weekTasks = weekDays.flatMap((day) => week[day] ?? []);
  const completedTasks = weekTasks.filter((task) => task.status === 'completed').length;
  const pendingTasks = weekTasks
    .filter((task) => task.status === 'pending')
    .sort((a, b) => a.task_date.localeCompare(b.task_date));

  const avgQuizScore =
    attemptsTotal > 0 && data?.progress ? data.progress.avg_quiz_score : null;
  const dailyBudget = user?.daily_study_hours ?? 0;
  const todayMinutes = (week[localIsoDate(new Date())] ?? []).reduce(
    (sum, task) => sum + task.duration_minutes,
    0,
  );

  const activity = weekDays.map((day) => ({
    day: weekdayShort(day),
    date: day,
    completed: (week[day] ?? []).filter((task) => task.status === 'completed').length,
    quizzes: attempts.filter((attempt) => localIsoDate(new Date(attempt.created_at)) === day).length,
  }));
  const hasActivity = activity.some((entry) => entry.completed + entry.quizzes > 0);

  const recentActivity = [
    ...(data?.notes?.items ?? []).map((note) => ({
      key: `note-${note.id}`,
      icon: StickyNote,
      title: `Note created · ${note.title}`,
      at: note.created_at,
      to: '/notes',
    })),
    ...(data?.documents?.items ?? []).map((doc) => ({
      key: `doc-${doc.id}`,
      icon: FileText,
      title: `Document uploaded · ${doc.filename}`,
      at: doc.created_at,
      to: '/documents',
    })),
    ...attempts.slice(0, 10).map((attempt) => ({
      key: `attempt-${attempt.id}`,
      icon: ClipboardList,
      title: `Quiz attempt · ${formatPercent(attempt.score_percentage)}`,
      at: attempt.created_at,
      to: '/test-prep',
    })),
  ]
    .sort((a, b) => new Date(b.at).getTime() - new Date(a.at).getTime())
    .slice(0, 6);

  const isWorkspaceEmpty =
    !loading &&
    documentsTotal === 0 &&
    notesTotal === 0 &&
    setsTotal === 0 &&
    attemptsTotal === 0 &&
    weekTasks.length === 0;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Overview"
        title={`${greeting()}, ${firstName}`}
        subtitle="Here is what is happening in your study workspace today."
        actions={
          <>
            <Link
              to="/documents"
              className="inline-flex h-10 items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-700 shadow-sm transition hover:border-primary-200 hover:text-primary-700"
            >
              <Upload className="h-4 w-4" /> Upload document
            </Link>
            <Link
              to="/assistant"
              className="inline-flex h-10 items-center gap-2 rounded-xl bg-brand-gradient px-4 text-sm font-semibold text-white shadow-glow transition hover:opacity-95"
            >
              <Sparkles className="h-4 w-4" /> Ask StudyX
            </Link>
          </>
        }
      />

      {data?.errors.length ? (
        <Alert tone="warning" title="Some dashboard panels could not load">
          {data.errors.slice(0, 2).join(' · ')}
          {data.errors.length > 2 ? ` · +${data.errors.length - 2} more` : ''}
        </Alert>
      ) : null}

      <section className="relative overflow-hidden rounded-3xl bg-sidebar-gradient p-6 text-white shadow-glow sm:p-8">
        <div className="pointer-events-none absolute -right-10 -top-16 h-56 w-56 rounded-full bg-primary-400/25 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-20 left-1/3 h-56 w-56 rounded-full bg-fuchsia-400/15 blur-3xl" />
        <div className="relative flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-[11px] font-semibold text-indigo-100">
              <Flame className="h-3.5 w-3.5" /> Daily study summary
            </div>
            <h2 className="mt-4 text-xl font-bold leading-snug sm:text-2xl">
              {pendingTasks.length
                ? `${pendingTasks.length} study task${pendingTasks.length === 1 ? '' : 's'} waiting for you`
                : 'Your schedule is clear — a great moment to review'}
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-indigo-100/80">
              {dueCards.length} flashcard{dueCards.length === 1 ? '' : 's'} due today ·{' '}
              {todayMinutes} minutes scheduled today
              {dailyBudget ? ` · daily target ${dailyBudget}h` : ''}
              {avgQuizScore !== null ? ` · average quiz score ${formatPercent(avgQuizScore)}` : ''}
            </p>
            <div className="mt-5 flex flex-wrap gap-2">
              <Link
                to="/planner"
                className="inline-flex h-9 items-center gap-1.5 rounded-xl bg-white px-3.5 text-xs font-bold text-primary-700 transition hover:bg-indigo-50"
              >
                Open planner <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <Link
                to="/flashcards"
                className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 text-xs font-semibold text-white transition hover:bg-white/20"
              >
                Review flashcards
              </Link>
            </div>
          </div>
          <div className="w-full max-w-xs space-y-3 rounded-2xl border border-white/10 bg-white/10 p-4 backdrop-blur">
            <div className="flex items-center justify-between text-[11px] font-semibold text-indigo-100">
              <span>Weekly task completion</span>
              <span>
                {completedTasks}/{weekTasks.length || 0}
              </span>
            </div>
            <ProgressBar value={completedTasks} max={Math.max(weekTasks.length, 1)} tone="emerald" />
            <div className="flex items-center justify-between text-[11px] text-indigo-100/70">
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3 w-3" /> {user?.daily_study_hours ?? '—'}h daily target
              </span>
              <span className="inline-flex items-center gap-1">
                <Layers className="h-3 w-3" /> {dueCards.length} due
              </span>
            </div>
          </div>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard
          label="Study documents"
          value={String(documentsTotal)}
          hint={`${notesTotal} note${notesTotal === 1 ? '' : 's'} generated`}
          icon={FileText}
          loading={loading}
        />
        <StatCard
          label="Flashcards"
          value={String(totalCards)}
          hint={`${setsTotal} set${setsTotal === 1 ? '' : 's'} · ${dueCards.length} due today`}
          icon={Layers}
          tone="sky"
          loading={loading}
        />
        <StatCard
          label="Average quiz score"
          value={avgQuizScore === null ? '—' : formatPercent(avgQuizScore, 1)}
          hint={attemptsTotal ? `${attemptsTotal} attempt${attemptsTotal === 1 ? '' : 's'} recorded` : 'No quiz attempts yet'}
          icon={BarChart3}
          tone="emerald"
          loading={loading}
        />
        <StatCard
          label="Completed tasks"
          value={`${completedTasks}`}
          hint={`of ${weekTasks.length} scheduled this week`}
          icon={CheckCircle2}
          tone="amber"
          loading={loading}
        />
        <StatCard
          label="Notes"
          value={String(notesTotal)}
          hint="Saved in AI Notes"
          icon={StickyNote}
          tone="rose"
          loading={loading}
        />
      </section>

      {isWorkspaceEmpty ? (
        <Card className="p-2">
          <EmptyState
            icon={Sparkles}
            title="Your workspace is empty"
            description="Upload a PDF or text file and StudyX can generate notes, flashcards, quizzes, and a study plan from it — powered by the real agent backend."
            action={
              <div className="mt-1 flex flex-wrap justify-center gap-2">
                <Link
                  to="/documents"
                  className="inline-flex h-10 items-center gap-2 rounded-xl bg-brand-gradient px-4 text-sm font-semibold text-white shadow-glow"
                >
                  <Upload className="h-4 w-4" /> Upload your first document
                </Link>
                <Link
                  to="/assistant"
                  className="inline-flex h-10 items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-700"
                >
                  <MessageSquare className="h-4 w-4" /> Ask a question instead
                </Link>
              </div>
            }
          />
        </Card>
      ) : null}

      <section className="grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader
            title="Weekly learning activity"
            description="Completed tasks and quiz attempts per day (next 7 days from your planner)."
            actions={<Badge tone="primary">Live data</Badge>}
          />
          <div className="px-3 pb-4 pt-5">
            {loading ? (
              <div className="h-[260px] animate-pulse rounded-xl bg-slate-100" />
            ) : hasActivity ? (
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={activity} barGap={6} margin={{ top: 4, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis
                    dataKey="day"
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 11, fill: '#94a3b8' }}
                  />
                  <YAxis
                    allowDecimals={false}
                    tickLine={false}
                    axisLine={false}
                    width={28}
                    tick={{ fontSize: 11, fill: '#94a3b8' }}
                  />
                  <Tooltip
                    contentStyle={{
                      borderRadius: 12,
                      border: '1px solid #e2e8f0',
                      fontSize: 12,
                      boxShadow: '0 10px 30px -12px rgba(15,23,42,0.25)',
                    }}
                  />
                  <Legend iconType="circle" wrapperStyle={{ fontSize: 11, paddingTop: 8 }} />
                  <Bar dataKey="completed" name="Tasks completed" fill="#6366f1" radius={[6, 6, 0, 0]} maxBarSize={22} />
                  <Bar dataKey="quizzes" name="Quiz attempts" fill="#a78bfa" radius={[6, 6, 0, 0]} maxBarSize={22} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState
                icon={BarChart3}
                title="No activity recorded yet"
                description="Complete a planner task or take a practice quiz and your weekly chart will appear here."
                className="border-0 bg-transparent"
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Upcoming study tasks" description="Pending tasks from your planner." />
          <div className="space-y-2 p-5 pt-4">
            {loading ? (
              <div className="space-y-2">
                {[0, 1, 2].map((index) => (
                  <div key={index} className="h-12 animate-pulse rounded-xl bg-slate-100" />
                ))}
              </div>
            ) : pendingTasks.length ? (
              pendingTasks.slice(0, 5).map((task) => (
                <div key={task.id} className="flex items-start gap-3 rounded-xl border border-slate-100 px-3 py-2.5">
                  <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
                    <CalendarDays className="h-3.5 w-3.5" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-semibold text-slate-700">{task.title}</p>
                    <p className="text-[11px] text-slate-400">
                      {task.task_date} · {task.duration_minutes} min
                    </p>
                  </div>
                </div>
              ))
            ) : (
              <EmptyState
                icon={CalendarDays}
                title="No pending tasks"
                description="Create a study plan to schedule daily review blocks."
                className="border-0 bg-transparent py-8"
                action={
                  <Link to="/planner" className="text-xs font-semibold text-primary-600 hover:underline">
                    Create a study plan
                  </Link>
                }
              />
            )}
            {pendingTasks.length > 5 ? (
              <Link to="/planner" className="block pt-1 text-center text-xs font-semibold text-primary-600 hover:underline">
                View all {pendingTasks.length} tasks
              </Link>
            ) : null}
          </div>
        </Card>
      </section>

      <section className="grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader title="Recent study activity" description="Notes, documents, and quiz attempts from your account." />
          <div className="p-5 pt-4">
            {loading ? (
              <div className="space-y-2">
                {[0, 1, 2, 3].map((index) => (
                  <div key={index} className="h-11 animate-pulse rounded-xl bg-slate-100" />
                ))}
              </div>
            ) : recentActivity.length ? (
              <ul className="divide-y divide-slate-100">
                {recentActivity.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li key={item.key}>
                      <Link
                        to={item.to}
                        className="flex items-center gap-3 rounded-lg px-1 py-2.5 transition hover:bg-slate-50"
                      >
                        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                          <Icon className="h-4 w-4" />
                        </span>
                        <p className="min-w-0 flex-1 truncate text-xs font-medium text-slate-700">{item.title}</p>
                        <span className="shrink-0 text-[11px] text-slate-400">{formatRelative(item.at)}</span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <EmptyState
                icon={Clock}
                title="No recent activity"
                description="Your uploaded documents, generated notes, and quiz attempts will show up here."
                className="border-0 bg-transparent py-8"
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Quick actions" description="Jump straight into a study workflow." />
          <div className="grid gap-2 p-5 pt-4">
            {QUICK_ACTIONS.map((action) => {
              const Icon = action.icon;
              return (
                <Link
                  key={action.to}
                  to={action.to}
                  className="group flex items-center gap-3 rounded-xl border border-slate-100 px-3 py-2.5 transition hover:border-primary-200 hover:bg-primary-50/40"
                >
                  <span className={cn('flex h-9 w-9 items-center justify-center rounded-xl ring-1', action.tone)}>
                    <Icon className="h-4 w-4" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-semibold text-slate-800">{action.label}</p>
                    <p className="truncate text-[11px] text-slate-400">{action.description}</p>
                  </div>
                  <ArrowRight className="h-3.5 w-3.5 text-slate-300 transition group-hover:text-primary-500" />
                </Link>
              );
            })}
          </div>
        </Card>
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        <Card className="p-5">
          <div className="flex items-center gap-2 text-primary-600">
            <Zap className="h-4 w-4" />
            <p className="text-xs font-bold uppercase tracking-wide">Flashcard review</p>
          </div>
          <p className="mt-3 text-2xl font-bold text-slate-900">{dueCards.length}</p>
          <p className="mt-1 text-xs text-slate-400">cards due for review today</p>
          <Link to="/flashcards" className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-primary-600 hover:underline">
            Start reviewing <ArrowRight className="h-3 w-3" />
          </Link>
        </Card>
        <Card className="p-5">
          <div className="flex items-center gap-2 text-emerald-600">
            <Brain className="h-4 w-4" />
            <p className="text-xs font-bold uppercase tracking-wide">Mastery</p>
          </div>
          <p className="mt-3 text-2xl font-bold text-slate-900">
            {data?.progress ? formatPercent(data.progress.retention_rate, 0) : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-400">
            {data?.progress?.mastery_trend.length
              ? `tracked across ${data.progress.mastery_trend.length} topics`
              : 'no topic mastery recorded yet'}
          </p>
          <Link to="/progress" className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-emerald-600 hover:underline">
            View progress <ArrowRight className="h-3 w-3" />
          </Link>
        </Card>
        <Card className="p-5">
          <div className="flex items-center gap-2 text-amber-600">
            <BookOpen className="h-4 w-4" />
            <p className="text-xs font-bold uppercase tracking-wide">Study material</p>
          </div>
          <p className="mt-3 text-2xl font-bold text-slate-900">{documentsTotal}</p>
          <p className="mt-1 text-xs text-slate-400">documents ready for the AI agent</p>
          <Link to="/documents" className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-amber-600 hover:underline">
            Manage documents <ArrowRight className="h-3 w-3" />
          </Link>
        </Card>
      </section>
    </div>
  );
}
