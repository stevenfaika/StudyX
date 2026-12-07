import {
  ClipboardList,
  History,
  Loader2,
  Play,
  Sparkles,
  Target,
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
import { Skeleton } from '@/components/ui/Spinner';
import { Tabs } from '@/components/ui/Tabs';
import { AgentMeta } from '@/features/agent/AgentMeta';
import { QuizRunner } from '@/features/quizzes/QuizRunner';
import { useToast } from '@/context/ToastContext';
import { useAsync } from '@/hooks/useAsync';
import { agentService } from '@/services/agent.service';
import { documentsService } from '@/services/documents.service';
import { quizzesService } from '@/services/quizzes.service';
import type { AgentChatResponse, Quiz, QuizDetail } from '@/types';
import { extractApiMessage } from '@/utils/errors';
import { formatDateTime, formatPercent, humanize } from '@/utils/format';

const QUESTION_TYPE_OPTIONS = [
  { value: 'multiple_choice', label: 'Multiple choice' },
  { value: 'true_false', label: 'True / false' },
  { value: 'short_answer', label: 'Short answer' },
];

export function TestPrepPage() {
  const { pushToast } = useToast();
  const [tab, setTab] = useState('quizzes');
  const quizzes = useAsync(() => quizzesService.list({ page: 1, page_size: 20 }), []);
  const attempts = useAsync(() => quizzesService.listAttempts({ page: 1, page_size: 30 }), []);

  const [activeQuiz, setActiveQuiz] = useState<QuizDetail | null>(null);
  const [loadingQuizId, setLoadingQuizId] = useState<number | null>(null);
  const [openError, setOpenError] = useState<string | null>(null);

  const [generateOpen, setGenerateOpen] = useState(false);
  const [sourceMode, setSourceMode] = useState<'text' | 'document'>('text');
  const [sourceText, setSourceText] = useState('');
  const [documentId, setDocumentId] = useState('');
  const [topic, setTopic] = useState('');
  const [title, setTitle] = useState('');
  const [count, setCount] = useState('5');
  const [difficulty, setDifficulty] = useState('medium');
  const [questionTypes, setQuestionTypes] = useState<string[]>(['multiple_choice']);
  const [generating, setGenerating] = useState(false);
  const [generated, setGenerated] = useState<AgentChatResponse | null>(null);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const documents = useAsync(() => documentsService.list({ page: 1, page_size: 100 }), []);

  const openQuiz = async (quiz: Quiz) => {
    setOpenError(null);
    setLoadingQuizId(quiz.id);
    try {
      const detail = await quizzesService.get(quiz.id);
      setActiveQuiz(detail);
    } catch (error) {
      setOpenError(extractApiMessage(error));
    } finally {
      setLoadingQuizId(null);
    }
  };

  const resetForm = () => {
    setSourceMode('text');
    setSourceText('');
    setDocumentId('');
    setTopic('');
    setTitle('');
    setCount('5');
    setDifficulty('medium');
    setQuestionTypes(['multiple_choice']);
    setGenerated(null);
    setGenerateError(null);
  };

  const toggleQuestionType = (value: string) => {
    setQuestionTypes((current) => {
      if (current.includes(value)) {
        const next = current.filter((item) => item !== value);
        return next.length ? next : current;
      }
      return [...current, value];
    });
  };

  const handleGenerate = async () => {
    setGenerateError(null);
    const trimmed = sourceText.trim();
    const docId = documentId ? Number(documentId) : null;
    if (sourceMode === 'text' && trimmed.length < 20 && !topic.trim()) {
      setGenerateError('Paste at least 20 characters of material or provide a topic.');
      return;
    }
    if (sourceMode === 'document' && !docId && !topic.trim()) {
      setGenerateError('Select a document or provide a topic.');
      return;
    }
    if (!questionTypes.length) {
      setGenerateError('Choose at least one question type.');
      return;
    }

    const beforeIds = new Set((quizzes.data?.items ?? []).map((quiz) => quiz.id));
    setGenerating(true);
    setGenerated(null);
    try {
      const result = await agentService.chat({
        message: `Create a practice test${topic.trim() ? ` on ${topic.trim()}` : ''}.`,
        options: {
          ...(sourceMode === 'text' && trimmed ? { source_text: trimmed } : {}),
          ...(sourceMode === 'document' && docId ? { document_id: docId } : {}),
          ...(topic.trim() ? { topic: topic.trim() } : {}),
          ...(title.trim() ? { title: title.trim() } : {}),
          count: Number(count),
          difficulty,
          question_types: questionTypes,
        },
      });
      setGenerated(result);

      const refreshed = await quizzesService.list({ page: 1, page_size: 20 });
      quizzes.setData(refreshed);
      attempts.reload();
      pushToast('Practice quiz generated.', 'success');

      const created = refreshed.items.find((quiz) => !beforeIds.has(quiz.id));
      if (created) {
        const detail = await quizzesService.get(created.id);
        setActiveQuiz(detail);
        setGenerateOpen(false);
      }
    } catch (error) {
      setGenerateError(extractApiMessage(error, 'The quiz could not be generated.'));
    } finally {
      setGenerating(false);
    }
  };

  if (activeQuiz) {
    return (
      <div className="space-y-5">
        <PageHeader
          eyebrow="Practice"
          title="Test Preparation"
          subtitle="Answer every question, then submit for a score, correct answers, and explanations."
        />
        <QuizRunner
          quiz={activeQuiz}
          onExit={() => setActiveQuiz(null)}
          onGraded={() => {
            attempts.reload();
            quizzes.reload();
          }}
        />
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Practice & assess"
        title="Test Preparation"
        subtitle="Generate practice quizzes from your material, take them here, and track every attempt."
        actions={
          <Button
            leftIcon={<Sparkles className="h-4 w-4" />}
            onClick={() => {
              resetForm();
              setGenerateOpen(true);
            }}
          >
            Generate a quiz
          </Button>
        }
      />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Tabs
          value={tab}
          onChange={setTab}
          items={[
            { key: 'quizzes', label: `Quizzes (${quizzes.data?.meta.total ?? 0})`, icon: ClipboardList },
            { key: 'history', label: `History (${attempts.data?.meta.total ?? 0})`, icon: History },
          ]}
        />
      </div>

      {openError ? (
        <Alert tone="danger" onDismiss={() => setOpenError(null)}>
          {openError}
        </Alert>
      ) : null}

      {tab === 'quizzes' ? (
        quizzes.loading ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {[0, 1, 2].map((index) => (
              <Skeleton key={index} className="h-36" />
            ))}
          </div>
        ) : quizzes.error ? (
          <ErrorState message={quizzes.error} onRetry={quizzes.reload} />
        ) : quizzes.data && quizzes.data.items.length ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {quizzes.data.items.map((quiz) => (
              <Card key={quiz.id} className="flex flex-col p-5 transition hover:border-primary-200">
                <div className="flex items-start justify-between gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 ring-1 ring-emerald-100">
                    <Target className="h-5 w-5" />
                  </span>
                  <Badge tone="primary">{humanize(quiz.difficulty)}</Badge>
                </div>
                <h3 className="mt-3 line-clamp-2 text-sm font-bold text-slate-900">{quiz.title}</h3>
                <p className="mt-1 text-[11px] text-slate-400">
                  {quiz.question_count} questions · {formatDateTime(quiz.created_at)}
                </p>
                <div className="mt-auto pt-4">
                  <Button
                    fullWidth
                    size="sm"
                    loading={loadingQuizId === quiz.id}
                    leftIcon={<Play className="h-3.5 w-3.5" />}
                    onClick={() => void openQuiz(quiz)}
                  >
                    Start quiz
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        ) : (
          <Card className="p-2">
            <EmptyState
              icon={ClipboardList}
              title="No practice quizzes yet"
              description="Generate a quiz from a document, pasted notes, or a topic. Questions are saved so you can retake them later."
              action={
                <Button
                  leftIcon={<Sparkles className="h-4 w-4" />}
                  onClick={() => {
                    resetForm();
                    setGenerateOpen(true);
                  }}
                >
                  Generate your first quiz
                </Button>
              }
            />
          </Card>
        )
      ) : attempts.loading ? (
        <div className="space-y-2">
          {[0, 1, 2].map((index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : attempts.error ? (
        <ErrorState message={attempts.error} onRetry={attempts.reload} />
      ) : attempts.data && attempts.data.items.length ? (
        <Card>
          <CardHeader title="Quiz history" description="Every graded attempt recorded in your account." />
          <div className="overflow-x-auto p-5 pt-3">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-[10px] uppercase tracking-wide text-slate-400">
                  <th className="pb-2 pr-4 font-semibold">Attempt</th>
                  <th className="pb-2 pr-4 font-semibold">Score</th>
                  <th className="pb-2 pr-4 font-semibold">Duration</th>
                  <th className="pb-2 font-semibold">Taken</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {attempts.data.items.map((attempt) => {
                  const score = Math.round(attempt.score_percentage);
                  return (
                    <tr key={attempt.id}>
                      <td className="py-2.5 pr-4 font-medium text-slate-700">#{attempt.id}</td>
                      <td className="py-2.5 pr-4">
                        <Badge tone={score >= 70 ? 'success' : score >= 50 ? 'warning' : 'danger'}>
                          {formatPercent(attempt.score_percentage, 0)}
                        </Badge>
                      </td>
                      <td className="py-2.5 pr-4 text-slate-500">
                        {attempt.duration_seconds
                          ? `${Math.max(1, Math.round(attempt.duration_seconds / 60))} min`
                          : '—'}
                      </td>
                      <td className="py-2.5 text-slate-500">{formatDateTime(attempt.created_at)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      ) : (
        <Card className="p-2">
          <EmptyState
            icon={History}
            title="No quiz attempts yet"
            description="Take a practice quiz and your score history will appear here."
            className="border-0 bg-transparent"
          />
        </Card>
      )}

      <Modal
        open={generateOpen}
        onClose={() => {
          if (!generating) setGenerateOpen(false);
        }}
        title="Generate a practice quiz"
        description="Questions are created by the TestPrepSkill and persisted by the backend."
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setGenerateOpen(false)} disabled={generating}>
              {generated ? 'Close' : 'Cancel'}
            </Button>
            {!generated ? (
              <Button loading={generating} onClick={() => void handleGenerate()} leftIcon={<Sparkles className="h-4 w-4" />}>
                Generate quiz
              </Button>
            ) : (
              <Button onClick={() => setGenerateOpen(false)}>View quizzes</Button>
            )}
          </>
        }
      >
        {generateError ? (
          <Alert tone="danger" className="mb-4" onDismiss={() => setGenerateError(null)}>
            {generateError}
          </Alert>
        ) : null}

        {generated ? (
          <div className="space-y-4">
            <AgentMeta meta={generated} />
            <div className="rounded-xl border border-slate-100 bg-slate-50/70 px-4 py-3">
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700">{generated.response}</p>
            </div>
          </div>
        ) : generating ? (
          <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-center">
            <Loader2 className="h-7 w-7 animate-spin text-primary-500" />
            <p className="text-sm font-semibold text-slate-800">Writing your practice questions…</p>
            <p className="max-w-sm text-xs text-slate-500">
              The agent is generating prompts, answer keys, and explanations.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1 text-xs">
              <button
                type="button"
                onClick={() => setSourceMode('text')}
                className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                  sourceMode === 'text' ? 'bg-white text-primary-700 shadow-sm' : 'text-slate-500'
                }`}
              >
                Paste text
              </button>
              <button
                type="button"
                onClick={() => setSourceMode('document')}
                className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                  sourceMode === 'document' ? 'bg-white text-primary-700 shadow-sm' : 'text-slate-500'
                }`}
              >
                My document
              </button>
            </div>

            {sourceMode === 'text' ? (
              <Field label="Source material" htmlFor="quiz-source" hint={`${sourceText.length}/20000 characters`}>
                <Textarea
                  id="quiz-source"
                  rows={6}
                  maxLength={20000}
                  placeholder="Paste the material the quiz should cover (optional if you provide a topic)…"
                  value={sourceText}
                  onChange={(event) => setSourceText(event.target.value)}
                />
              </Field>
            ) : (
              <Field label="Document" htmlFor="quiz-document" hint="Only your own documents are available.">
                <Select
                  id="quiz-document"
                  value={documentId}
                  onChange={(event) => setDocumentId(event.target.value)}
                >
                  <option value="">Select a document…</option>
                  {(documents.data?.items ?? []).map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.filename}
                    </option>
                  ))}
                </Select>
              </Field>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Topic" htmlFor="quiz-topic" hint="Used when no source material is provided.">
                <Input
                  id="quiz-topic"
                  value={topic}
                  placeholder="e.g. Linear equations"
                  onChange={(event) => setTopic(event.target.value)}
                />
              </Field>
              <Field label="Quiz title" htmlFor="quiz-title" hint="Optional.">
                <Input
                  id="quiz-title"
                  value={title}
                  maxLength={200}
                  placeholder="e.g. Algebra check-in"
                  onChange={(event) => setTitle(event.target.value)}
                />
              </Field>
              <Field label="Question count" htmlFor="quiz-count">
                <Select id="quiz-count" value={count} onChange={(event) => setCount(event.target.value)}>
                  {[3, 5, 10, 15, 20].map((value) => (
                    <option key={value} value={value}>
                      {value} questions
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Difficulty" htmlFor="quiz-difficulty">
                <Select
                  id="quiz-difficulty"
                  value={difficulty}
                  onChange={(event) => setDifficulty(event.target.value)}
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </Select>
              </Field>
            </div>

            <fieldset>
              <legend className="mb-1.5 text-xs font-semibold text-slate-700">Question types</legend>
              <div className="flex flex-wrap gap-2">
                {QUESTION_TYPE_OPTIONS.map((option) => {
                  const active = questionTypes.includes(option.value);
                  return (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() => toggleQuestionType(option.value)}
                      aria-pressed={active}
                      className={`rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                        active
                          ? 'border-primary-300 bg-primary-50 text-primary-800'
                          : 'border-slate-200 text-slate-500 hover:border-primary-200'
                      }`}
                    >
                      {option.label}
                    </button>
                  );
                })}
              </div>
              <p className="mt-1.5 text-[11px] text-slate-400">
                All three types are supported by the backend quiz engine and are graded automatically.
              </p>
            </fieldset>
          </div>
        )}
      </Modal>
    </div>
  );
}
