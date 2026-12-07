import {
  CalendarDays,
  CalendarRange,
  Check,
  Clock,
  Info,
  Loader2,
  SkipForward,
  Sparkles,
  Target,
  Trash2,
} from 'lucide-react';
import { useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Field, Input, Select, Textarea } from '@/components/ui/Field';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { Skeleton } from '@/components/ui/Spinner';
import { Tabs } from '@/components/ui/Tabs';
import { AgentMeta } from '@/features/agent/AgentMeta';
import { useToast } from '@/context/ToastContext';
import { useAsync } from '@/hooks/useAsync';
import { agentService } from '@/services/agent.service';
import { plannerService } from '@/services/planner.service';
import type { AgentChatResponse, StudyTask, TaskStatus } from '@/types';
import { cn } from '@/utils/cn';
import { extractApiMessage } from '@/utils/errors';
import { formatDate, todayIso, weekdayShort } from '@/utils/format';

const STATUS_TONES: Record<TaskStatus, 'success' | 'warning' | 'neutral'> = {
  completed: 'success',
  pending: 'warning',
  skipped: 'neutral',
};

export function PlannerPage() {
  const { pushToast } = useToast();
  const [view, setView] = useState<'week' | 'today'>('week');
  const week = useAsync(() => plannerService.week(), []);
  const today = useAsync(() => plannerService.today(), []);
  const [updatingId, setUpdatingId] = useState<number | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<StudyTask | null>(null);
  const [deletingTask, setDeletingTask] = useState(false);

  const [createOpen, setCreateOpen] = useState(false);
  const [subjects, setSubjects] = useState('');
  const [goal, setGoal] = useState('');
  const [deadline, setDeadline] = useState('');
  const [dailyHours, setDailyHours] = useState('2');
  const [difficulty, setDifficulty] = useState('3');
  const [creating, setCreating] = useState(false);
  const [generated, setGenerated] = useState<AgentChatResponse | null>(null);
  const [createError, setCreateError] = useState<string | null>(null);

  const todayDate = todayIso();
  const weekEntries = Object.entries(week.data ?? {}).sort(([a], [b]) => a.localeCompare(b));
  const weekTasks = weekEntries.flatMap(([, tasks]) => tasks);
  const completed = weekTasks.filter((task) => task.status === 'completed').length;
  const todayTasks = today.data ?? [];

  const updateStatus = async (task: StudyTask, status: TaskStatus) => {
    setUpdatingId(task.id);
    try {
      await plannerService.updateTaskStatus(task.id, status);
      week.reload();
      today.reload();
      pushToast(
        status === 'completed'
          ? 'Task marked as completed.'
          : status === 'skipped'
            ? 'Task skipped.'
            : 'Task reopened.',
        'success',
      );
    } catch (error) {
      pushToast(extractApiMessage(error), 'error');
    } finally {
      setUpdatingId(null);
    }
  };

  const deleteTask = async () => {
    if (!deleteTarget) return;
    setDeletingTask(true);
    try {
      await plannerService.removeTask(deleteTarget.id);
      pushToast('Task deleted.', 'success');
      setDeleteTarget(null);
      week.reload();
      today.reload();
    } catch (error) {
      pushToast(extractApiMessage(error), 'error');
    } finally {
      setDeletingTask(false);
    }
  };

  const resetForm = () => {
    setSubjects('');
    setGoal('');
    setDeadline('');
    setDailyHours('2');
    setDifficulty('3');
    setGenerated(null);
    setCreateError(null);
  };

  const handleCreate = async () => {
    setCreateError(null);
    const subjectList = subjects
      .split(/[,;]/)
      .map((item) => item.trim())
      .filter(Boolean);

    if (!subjectList.length) {
      setCreateError('Add at least one subject.');
      return;
    }
    if (!deadline) {
      setCreateError('Choose a deadline for the plan.');
      return;
    }
    if (deadline < todayDate) {
      setCreateError('The deadline must be today or later.');
      return;
    }
    const hours = Number(dailyHours);
    if (!Number.isFinite(hours) || hours < 0.5 || hours > 16) {
      setCreateError('Daily study hours must be between 0.5 and 16.');
      return;
    }

    setCreating(true);
    setGenerated(null);
    try {
      const result = await agentService.chat({
        message: `Create a study plan for ${subjectList.join(', ')} with a deadline of ${deadline}.`,
        options: {
          subjects: subjectList,
          deadline,
          daily_hours: hours,
          difficulty: Number(difficulty),
          ...(goal.trim() ? { goal: goal.trim() } : {}),
        },
      });
      setGenerated(result);
      if (result.success) {
        week.reload();
        today.reload();
        pushToast('Study plan created and tasks scheduled.', 'success');
      }
    } catch (error) {
      setCreateError(extractApiMessage(error, 'The study plan could not be created.'));
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Schedule"
        title="Study Planner"
        subtitle="Build a realistic day-by-day plan from your subjects, deadline, and available study time."
        actions={
          <Button
            leftIcon={<Sparkles className="h-4 w-4" />}
            onClick={() => {
              resetForm();
              setCreateOpen(true);
            }}
          >
            Create study plan
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="p-5">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">This week</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {completed}/{weekTasks.length}
          </p>
          <div className="mt-3">
            <ProgressBar value={completed} max={Math.max(weekTasks.length, 1)} size="sm" tone="emerald" />
          </div>
          <p className="mt-2 text-[11px] text-slate-400">tasks completed</p>
        </Card>
        <Card className="p-5">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">Today</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">{todayTasks.length}</p>
          <p className="mt-2 text-[11px] text-slate-400">
            {todayTasks.filter((task) => task.status === 'completed').length} completed ·{' '}
            {todayTasks.filter((task) => task.status === 'pending').length} pending
          </p>
        </Card>
        <Card className="p-5">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">Planned minutes</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {weekTasks.reduce((sum, task) => sum + task.duration_minutes, 0)}
          </p>
          <p className="mt-2 text-[11px] text-slate-400">minutes across the next 7 days</p>
        </Card>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Tabs
          value={view}
          onChange={(value) => setView(value as 'week' | 'today')}
          items={[
            { key: 'week', label: 'Week view', icon: CalendarRange },
            { key: 'today', label: 'Today', icon: CalendarDays },
          ]}
        />
        <p className="flex items-center gap-1.5 text-[11px] text-slate-400">
          <Clock className="h-3.5 w-3.5" /> Times come from your saved study tasks.
        </p>
      </div>

      <Alert tone="info" title="Task editing limitation">
        <Info className="mr-1 inline h-3 w-3" />
        Task status and deletion are supported by the backend. Editing a task&apos;s title or duration is
        not, so those controls are intentionally not shown. Regenerating a plan replaces the scheduled
        tasks.
      </Alert>

      {view === 'week' ? (
        week.loading ? (
          <div className="grid gap-3 lg:grid-cols-2 xl:grid-cols-3">
            {[0, 1, 2, 3, 4, 5].map((index) => (
              <Skeleton key={index} className="h-40" />
            ))}
          </div>
        ) : week.error ? (
          <ErrorState message={week.error} onRetry={week.reload} />
        ) : weekEntries.length === 0 || weekTasks.length === 0 ? (
          <Card className="p-2">
            <EmptyState
              icon={CalendarDays}
              title="No study tasks scheduled"
              description="Create a study plan with subjects and a deadline. The planner will distribute review blocks across the available days without exceeding your daily time budget."
              action={
                <Button
                  leftIcon={<Sparkles className="h-4 w-4" />}
                  onClick={() => {
                    resetForm();
                    setCreateOpen(true);
                  }}
                >
                  Create a study plan
                </Button>
              }
            />
          </Card>
        ) : (
          <div className="grid gap-3 lg:grid-cols-2 xl:grid-cols-3">
            {weekEntries.map(([date, tasks]) => {
              const isToday = date === todayDate;
              return (
                <Card
                  key={date}
                  className={cn('p-4', isToday && 'border-primary-200 ring-2 ring-primary-100')}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-[11px] font-bold uppercase tracking-wide text-slate-400">
                        {weekdayShort(date)}
                      </p>
                      <p className="text-sm font-bold text-slate-900">{formatDate(date)}</p>
                    </div>
                    {isToday ? <Badge tone="primary">Today</Badge> : null}
                  </div>

                  <div className="mt-3 space-y-2">
                    {tasks.length ? (
                      tasks.map((task) => (
                        <div key={task.id} className="rounded-xl border border-slate-100 bg-slate-50/60 px-3 py-2.5">
                          <div className="flex items-start justify-between gap-2">
                            <p
                              className={cn(
                                'text-xs font-semibold leading-snug text-slate-700',
                                task.status === 'completed' && 'text-slate-400 line-through',
                                task.status === 'skipped' && 'text-slate-400',
                              )}
                            >
                              {task.title}
                            </p>
                            <Badge tone={STATUS_TONES[task.status]}>{task.status}</Badge>
                          </div>
                          <div className="mt-1.5 flex items-center justify-between gap-2">
                            <span className="text-[10px] text-slate-400">{task.duration_minutes} min</span>
                            <div className="flex items-center gap-1">
                              {task.status === 'pending' ? (
                                <>
                                  <Button
                                    size="sm"
                                    variant="secondary"
                                    className="h-7 px-2 text-[10px]"
                                    loading={updatingId === task.id}
                                    onClick={() => void updateStatus(task, 'completed')}
                                    leftIcon={<Check className="h-3 w-3" />}
                                  >
                                    Done
                                  </Button>
                                  <Button
                                    size="sm"
                                    variant="ghost"
                                    className="h-7 px-2 text-[10px]"
                                    disabled={updatingId === task.id}
                                    onClick={() => void updateStatus(task, 'skipped')}
                                    leftIcon={<SkipForward className="h-3 w-3" />}
                                  >
                                    Skip
                                  </Button>
                                </>
                              ) : (
                                <Button
                                  size="sm"
                                  variant="ghost"
                                  className="h-7 px-2 text-[10px]"
                                  loading={updatingId === task.id}
                                  onClick={() => void updateStatus(task, 'pending')}
                                >
                                  Reopen
                                </Button>
                              )}
                              <button
                                type="button"
                                aria-label={`Delete ${task.title}`}
                                onClick={() => setDeleteTarget(task)}
                                className="rounded-lg p-1 text-slate-300 transition hover:bg-rose-50 hover:text-rose-600"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            </div>
                          </div>
                        </div>
                      ))
                    ) : (
                      <p className="rounded-xl border border-dashed border-slate-200 px-3 py-4 text-center text-[11px] text-slate-400">
                        No tasks scheduled
                      </p>
                    )}
                  </div>
                </Card>
              );
            })}
          </div>
        )
      ) : today.loading ? (
        <div className="space-y-2">
          {[0, 1, 2].map((index) => (
            <Skeleton key={index} className="h-20" />
          ))}
        </div>
      ) : today.error ? (
        <ErrorState message={today.error} onRetry={today.reload} />
      ) : todayTasks.length ? (
        <Card>
          <CardHeader
            title="Today's study tasks"
            description={`${todayTasks.filter((task) => task.status === 'completed').length} of ${todayTasks.length} completed`}
          />
          <div className="space-y-2 p-5 pt-3">
            {todayTasks.map((task) => (
              <div
                key={task.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-100 px-4 py-3"
              >
                <div className="flex min-w-0 items-start gap-3">
                  <span className="mt-0.5 flex h-8 w-8 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                    <Target className="h-4 w-4" />
                  </span>
                  <div className="min-w-0">
                    <p
                      className={cn(
                        'text-sm font-semibold text-slate-800',
                        task.status === 'completed' && 'text-slate-400 line-through',
                      )}
                    >
                      {task.title}
                    </p>
                    <p className="text-[11px] text-slate-400">
                      {task.task_type.replace(/_/g, ' ')} · {task.duration_minutes} min
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone={STATUS_TONES[task.status]}>{task.status}</Badge>
                  {task.status === 'pending' ? (
                    <>
                      <Button
                        size="sm"
                        loading={updatingId === task.id}
                        onClick={() => void updateStatus(task, 'completed')}
                        leftIcon={<Check className="h-3.5 w-3.5" />}
                      >
                        Mark done
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={updatingId === task.id}
                        onClick={() => void updateStatus(task, 'skipped')}
                      >
                        Skip
                      </Button>
                    </>
                  ) : (
                    <Button
                      size="sm"
                      variant="secondary"
                      loading={updatingId === task.id}
                      onClick={() => void updateStatus(task, 'pending')}
                    >
                      Reopen
                    </Button>
                  )}
                  <button
                    type="button"
                    aria-label={`Delete ${task.title}`}
                    onClick={() => setDeleteTarget(task)}
                    className="rounded-lg p-1.5 text-slate-300 transition hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Card>
      ) : (
        <Card className="p-2">
          <EmptyState
            icon={CalendarDays}
            title="Nothing scheduled for today"
            description="Your plan has no tasks for today, or you have not created a plan yet."
            action={
              <Button
                leftIcon={<Sparkles className="h-4 w-4" />}
                onClick={() => {
                  resetForm();
                  setCreateOpen(true);
                }}
              >
                Create a study plan
              </Button>
            }
          />
        </Card>
      )}

      <Modal
        open={createOpen}
        onClose={() => {
          if (!creating) setCreateOpen(false);
        }}
        title="Create a study plan"
        description="The StudyPlannerSkill distributes tasks without exceeding your daily time budget."
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setCreateOpen(false)} disabled={creating}>
              {generated ? 'Close' : 'Cancel'}
            </Button>
            {!generated ? (
              <Button loading={creating} onClick={() => void handleCreate()} leftIcon={<Sparkles className="h-4 w-4" />}>
                Generate plan
              </Button>
            ) : (
              <Button
                onClick={() => {
                  setCreateOpen(false);
                  week.reload();
                  today.reload();
                }}
              >
                View schedule
              </Button>
            )}
          </>
        }
      >
        {createError ? (
          <Alert tone="danger" className="mb-4" onDismiss={() => setCreateError(null)}>
            {createError}
          </Alert>
        ) : null}

        {generated ? (
          <div className="space-y-4">
            <AgentMeta meta={generated} />
            <div className="rounded-xl border border-slate-100 bg-slate-50/70 px-4 py-3">
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700">{generated.response}</p>
            </div>
          </div>
        ) : creating ? (
          <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-center">
            <Loader2 className="h-7 w-7 animate-spin text-primary-500" />
            <p className="text-sm font-semibold text-slate-800">Scheduling your study plan…</p>
            <p className="max-w-sm text-xs text-slate-500">
              Tasks are being distributed across the days before your deadline.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <Field
              label="Subjects"
              htmlFor="plan-subjects"
              required
              hint="Separate multiple subjects with commas (maximum 5)."
            >
              <Input
                id="plan-subjects"
                value={subjects}
                placeholder="e.g. Biology, Chemistry, Calculus"
                onChange={(event) => setSubjects(event.target.value)}
              />
            </Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Deadline" htmlFor="plan-deadline" required>
                <Input
                  id="plan-deadline"
                  type="date"
                  min={todayDate}
                  value={deadline}
                  onChange={(event) => setDeadline(event.target.value)}
                />
              </Field>
              <Field label="Available study hours / day" htmlFor="plan-hours" required>
                <Input
                  id="plan-hours"
                  type="number"
                  min={0.5}
                  max={16}
                  step={0.5}
                  value={dailyHours}
                  onChange={(event) => setDailyHours(event.target.value)}
                />
              </Field>
              <Field label="Difficulty" htmlFor="plan-difficulty" hint="1 = gentle, 5 = intensive.">
                <Select
                  id="plan-difficulty"
                  value={difficulty}
                  onChange={(event) => setDifficulty(event.target.value)}
                >
                  {[1, 2, 3, 4, 5].map((value) => (
                    <option key={value} value={value}>
                      {value} / 5
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Goal" htmlFor="plan-goal" hint="Optional — recorded with the plan.">
                <Textarea
                  id="plan-goal"
                  rows={2}
                  className="min-h-[44px]"
                  value={goal}
                  placeholder="e.g. Finish two full review cycles"
                  onChange={(event) => setGoal(event.target.value)}
                />
              </Field>
            </div>
            <Alert tone="info">
              Plan generation is handled by the agent. Existing generated tasks are replaced when you
              create a new plan.
            </Alert>
          </div>
        )}
      </Modal>

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete study task"
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={deletingTask}>
              Cancel
            </Button>
            <Button variant="danger" loading={deletingTask} onClick={() => void deleteTask()}>
              Delete task
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          {deleteTarget ? `“${deleteTarget.title}”` : 'This task'} will be removed from your schedule.
          Other tasks and your study plan are not affected.
        </p>
      </Modal>
    </div>
  );
}
