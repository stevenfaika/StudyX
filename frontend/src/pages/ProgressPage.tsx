import {
  Award,
  BarChart3,
  Brain,
  CheckCircle2,
  Layers,
  Lightbulb,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react';
import { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { PageHeader } from '@/components/ui/PageHeader';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { Skeleton } from '@/components/ui/Spinner';
import { StatCard } from '@/components/ui/StatCard';
import { AgentResultCard } from '@/features/agent/AgentResultCard';
import { useAsync } from '@/hooks/useAsync';
import { agentService } from '@/services/agent.service';
import { flashcardsService } from '@/services/flashcards.service';
import { plannerService } from '@/services/planner.service';
import { progressService } from '@/services/progress.service';
import { quizzesService } from '@/services/quizzes.service';
import type { AgentChatResponse, TopicProgress } from '@/types';
import { extractApiMessage } from '@/utils/errors';
import { formatPercent, weekdayShort } from '@/utils/format';

function localIsoDate(date: Date): string {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 10);
}

function masteryTone(score: number): 'success' | 'warning' | 'danger' {
  if (score >= 70) return 'success';
  if (score >= 50) return 'warning';
  return 'danger';
}

export function ProgressPage() {
  const progress = useAsync(() => progressService.dashboard(), []);
  const topics = useAsync(() => progressService.topics(), []);
  const attempts = useAsync(() => quizzesService.listAttempts({ page: 1, page_size: 50 }), []);
  const week = useAsync(() => plannerService.week(), []);
  const due = useAsync(() => flashcardsService.listDue(), []);

  const [recommendation, setRecommendation] = useState<AgentChatResponse | null>(null);
  const [recLoading, setRecLoading] = useState(false);
  const [recError, setRecError] = useState<string | null>(null);

  const topicRows = [...(topics.data ?? [])].sort((a, b) => b.mastery_score - a.mastery_score);
  const strongTopics = topicRows.filter((topic) => topic.mastery_score >= 70);
  const weakTopics = topicRows.filter((topic) => topic.mastery_score < 50);
  const emergingTopics = topicRows.filter(
    (topic) => topic.mastery_score >= 50 && topic.mastery_score < 70,
  );

  const weekEntries = Object.entries(week.data ?? {}).sort(([a], [b]) => a.localeCompare(b));
  const weekTasks = weekEntries.flatMap(([, tasks]) => tasks);
  const completedTasks = weekTasks.filter((task) => task.status === 'completed').length;
  const attemptItems = [...(attempts.data?.items ?? [])].sort(
    (a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
  );

  const activity = weekEntries.map(([date, tasks]) => ({
    day: weekdayShort(date),
    completed: tasks.filter((task) => task.status === 'completed').length,
    quizzes: (attempts.data?.items ?? []).filter(
      (attempt) => localIsoDate(new Date(attempt.created_at)) === date,
    ).length,
  }));
  const hasActivity = activity.some((entry) => entry.completed + entry.quizzes > 0);

  const performance = attemptItems.slice(-10).map((attempt, index) => ({
    label: `#${attempt.id ?? index + 1}`,
    score: Math.round(attempt.score_percentage),
  }));

  const masteryData = topicRows.slice(0, 8).map((topic) => ({
    topic: topic.topic.length > 18 ? `${topic.topic.slice(0, 17)}…` : topic.topic,
    mastery: Math.round(topic.mastery_score),
  }));

  const hasAnyData = Boolean(
    topicRows.length || attemptItems.length || weekTasks.length || (progress.data?.mastery_trend.length ?? 0),
  );

  const requestRecommendations = async () => {
    setRecLoading(true);
    setRecError(null);
    try {
      const result = await agentService.chat({
        message: 'Analyze my progress and recommend what I should study next.',
        options: {},
      });
      setRecommendation(result);
    } catch (error) {
      setRecError(extractApiMessage(error, 'Recommendations are unavailable right now.'));
    } finally {
      setRecLoading(false);
    }
  };

  if (progress.error && topics.error && !progress.data && !topics.data) {
    return (
      <div className="space-y-5">
        <PageHeader title="Progress Analysis" subtitle="Understand your mastery and study activity." />
        <ErrorState message={progress.error || topics.error || ''} onRetry={progress.reload} />
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Insights"
        title="Progress Analysis"
        subtitle="Mastery, quiz performance, and study activity — all computed from your own records."
        actions={
          <Button
            variant="secondary"
            leftIcon={<Sparkles className="h-4 w-4" />}
            loading={recLoading}
            disabled={!hasAnyData}
            onClick={() => void requestRecommendations()}
          >
            Get AI recommendations
          </Button>
        }
      />

      {!hasAnyData && !progress.loading && !topics.loading ? (
        <Alert tone="info" title="Not enough data yet">
          Take a practice quiz, review flashcards, or complete planner tasks. Progress analysis only uses
          real activity stored in your account — no estimated numbers are invented.
        </Alert>
      ) : null}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Average quiz score"
          value={attemptItems.length ? formatPercent(progress.data?.avg_quiz_score ?? 0, 1) : '—'}
          hint={attemptItems.length ? `${attempts.data?.meta.total ?? 0} attempts recorded` : 'No attempts yet'}
          icon={BarChart3}
          tone="primary"
          loading={progress.loading}
        />
        <StatCard
          label="Average mastery"
          value={topicRows.length ? formatPercent(progress.data?.retention_rate ?? 0, 0) : '—'}
          hint={`${topicRows.length} topics tracked`}
          icon={Brain}
          tone="emerald"
          loading={progress.loading}
        />
        <StatCard
          label="Completed tasks"
          value={String(completedTasks)}
          hint={`of ${weekTasks.length} scheduled this week`}
          icon={CheckCircle2}
          tone="amber"
          loading={week.loading}
        />
        <StatCard
          label="Flashcards due today"
          value={String(due.data?.length ?? 0)}
          hint="scheduled by spaced repetition"
          icon={Layers}
          tone="sky"
          loading={due.loading}
        />
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader
            title="Quiz performance"
            description="Scores from your most recent attempts, oldest to newest."
            actions={<Badge tone="primary">Recharts</Badge>}
          />
          <div className="px-3 pb-4 pt-4">
            {attempts.loading ? (
              <Skeleton className="h-[240px]" />
            ) : attempts.error ? (
              <ErrorState message={attempts.error} onRetry={attempts.reload} />
            ) : performance.length ? (
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={performance} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="label" tickLine={false} axisLine={false} tick={{ fontSize: 10, fill: '#94a3b8' }} />
                  <YAxis
                    domain={[0, 100]}
                    tickLine={false}
                    axisLine={false}
                    width={32}
                    tick={{ fontSize: 10, fill: '#94a3b8' }}
                  />
                  <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }} />
                  <Line
                    type="monotone"
                    dataKey="score"
                    name="Score %"
                    stroke="#4f46e5"
                    strokeWidth={2.5}
                    dot={{ r: 3, fill: '#4f46e5' }}
                    activeDot={{ r: 5 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState
                icon={BarChart3}
                title="No quiz attempts yet"
                description="Take a practice quiz from Test Preparation to see your score trend."
                className="border-0 bg-transparent"
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader
            title="Study activity"
            description="Completed planner tasks and quiz attempts over the next 7 days."
          />
          <div className="px-3 pb-4 pt-4">
            {week.loading || attempts.loading ? (
              <Skeleton className="h-[240px]" />
            ) : hasActivity ? (
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={activity} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="day" tickLine={false} axisLine={false} tick={{ fontSize: 10, fill: '#94a3b8' }} />
                  <YAxis allowDecimals={false} tickLine={false} axisLine={false} width={28} tick={{ fontSize: 10, fill: '#94a3b8' }} />
                  <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }} />
                  <Bar dataKey="completed" name="Tasks completed" fill="#34d399" radius={[5, 5, 0, 0]} maxBarSize={18} />
                  <Bar dataKey="quizzes" name="Quiz attempts" fill="#818cf8" radius={[5, 5, 0, 0]} maxBarSize={18} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState
                icon={TrendingUp}
                title="No study activity recorded"
                description="Complete a planner task or take a quiz and this chart will fill in."
                className="border-0 bg-transparent"
              />
            )}
          </div>
        </Card>
      </section>

      <section className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <Card>
          <CardHeader
            title="Topic mastery"
            description="Mastery scores are updated by quiz grades and flashcard reviews."
          />
          <div className="px-3 pb-4 pt-4">
            {topics.loading ? (
              <Skeleton className="h-[280px]" />
            ) : topics.error ? (
              <ErrorState message={topics.error} onRetry={topics.reload} />
            ) : masteryData.length ? (
              <ResponsiveContainer width="100%" height={Math.max(240, masteryData.length * 38)}>
                <BarChart data={masteryData} layout="vertical" margin={{ top: 0, right: 24, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
                  <XAxis
                    type="number"
                    domain={[0, 100]}
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 10, fill: '#94a3b8' }}
                  />
                  <YAxis
                    type="category"
                    dataKey="topic"
                    width={120}
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 11, fill: '#64748b' }}
                  />
                  <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }} />
                  <Bar dataKey="mastery" name="Mastery %" radius={[0, 6, 6, 0]} maxBarSize={16}>
                    {masteryData.map((entry) => (
                      <Cell
                        key={entry.topic}
                        fill={entry.mastery >= 70 ? '#34d399' : entry.mastery >= 50 ? '#fbbf24' : '#fb7185'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState
                icon={Target}
                title="No mastery data"
                description="Topic mastery appears after you take a quiz or review flashcards."
                className="border-0 bg-transparent"
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Strong & weak topics" description="Derived from your saved mastery scores." />
          <div className="space-y-4 p-5 pt-3">
            <TopicGroup
              title="Strong topics"
              tone="success"
              icon={Award}
              topics={strongTopics}
              emptyText="No topics have reached 70% mastery yet."
            />
            <TopicGroup
              title="Needs review"
              tone="danger"
              icon={Target}
              topics={weakTopics}
              emptyText="No weak topics detected."
            />
            {emergingTopics.length ? (
              <div>
                <p className="mb-2 text-[11px] font-bold uppercase tracking-wide text-slate-400">
                  Developing ({emergingTopics.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {emergingTopics.map((topic) => (
                    <Badge key={topic.id} tone="warning">
                      {topic.topic} · {Math.round(topic.mastery_score)}%
                    </Badge>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        </Card>
      </section>

      <section>
        {recError ? (
          <Alert tone="danger" className="mb-4" onDismiss={() => setRecError(null)}>
            {recError}
          </Alert>
        ) : null}
        {recLoading ? (
          <Card>
            <CardHeader title="AI recommendations" description="ProgressAnalysisSkill is reading your records…" />
            <div className="px-5 pb-5 pt-3">
              <Skeleton className="h-24" />
            </div>
          </Card>
        ) : recommendation ? (
          <AgentResultCard
            response={recommendation}
            title="AI recommendations"
            description="Generated from your real quizzes, flashcards, and study tasks."
          />
        ) : (
          <Card className="p-5">
            <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-50 text-violet-600 ring-1 ring-violet-100">
                  <Lightbulb className="h-5 w-5" />
                </span>
                <div>
                  <p className="text-sm font-bold text-slate-900">Want a study recommendation?</p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Ask the ProgressAnalysisSkill to identify weak topics and suggest next steps based on
                    your actual records.
                  </p>
                </div>
              </div>
              <Button
                variant="secondary"
                onClick={() => void requestRecommendations()}
                disabled={!hasAnyData}
                leftIcon={<Sparkles className="h-4 w-4" />}
              >
                Generate recommendations
              </Button>
            </div>
          </Card>
        )}
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        {topicRows.slice(0, 3).map((topic: TopicProgress) => (
          <Card key={topic.id} className="p-5">
            <div className="flex items-center justify-between gap-2">
              <p className="truncate text-xs font-bold text-slate-800">{topic.topic}</p>
              <Badge tone={masteryTone(topic.mastery_score)}>{Math.round(topic.mastery_score)}%</Badge>
            </div>
            <div className="mt-3">
              <ProgressBar
                value={topic.mastery_score}
                tone={topic.mastery_score >= 70 ? 'emerald' : topic.mastery_score >= 50 ? 'amber' : 'rose'}
                size="sm"
              />
            </div>
            <p className="mt-2 text-[11px] text-slate-400">
              {topic.total_quizzes_taken} quiz{topic.total_quizzes_taken === 1 ? '' : 'zes'} ·{' '}
              {topic.total_flashcard_reviews} flashcard reviews
            </p>
          </Card>
        ))}
      </section>
    </div>
  );
}

function TopicGroup({
  title,
  tone,
  icon: Icon,
  topics,
  emptyText,
}: {
  title: string;
  tone: 'success' | 'danger';
  icon: typeof Award;
  topics: TopicProgress[];
  emptyText: string;
}) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <p className="text-[11px] font-bold uppercase tracking-wide text-slate-400">{title}</p>
        <Badge tone={tone}>{topics.length}</Badge>
      </div>
      {topics.length ? (
        <ul className="space-y-2">
          {topics.slice(0, 5).map((topic) => (
            <li key={topic.id} className="space-y-1">
              <div className="flex items-center justify-between gap-2 text-xs">
                <span className="flex min-w-0 items-center gap-1.5 font-medium text-slate-700">
                  <Icon className="h-3.5 w-3.5 shrink-0" />
                  <span className="truncate">{topic.topic}</span>
                </span>
                <span className="shrink-0 font-semibold text-slate-500">{Math.round(topic.mastery_score)}%</span>
              </div>
              <ProgressBar
                value={topic.mastery_score}
                size="sm"
                tone={tone === 'success' ? 'emerald' : 'rose'}
              />
            </li>
          ))}
        </ul>
      ) : (
        <p className="rounded-lg border border-dashed border-slate-200 px-3 py-2 text-[11px] text-slate-400">
          {emptyText}
        </p>
      )}
    </div>
  );
}
