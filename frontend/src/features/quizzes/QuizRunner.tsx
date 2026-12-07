import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  RotateCcw,
  Send,
  Sparkles,
  XCircle,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { quizzesService } from '@/services/quizzes.service';
import type { QuizAttempt, QuizDetail, QuizQuestion } from '@/types';
import { cn } from '@/utils/cn';
import { extractApiMessage } from '@/utils/errors';
import { formatPercent, humanize } from '@/utils/format';

interface QuizRunnerProps {
  quiz: QuizDetail;
  onExit: () => void;
  onGraded?: (attempt: QuizAttempt) => void;
}

function parseOptions(question: QuizQuestion): string[] {
  if (!question.options) return [];
  try {
    const parsed = JSON.parse(question.options);
    return Array.isArray(parsed) ? parsed.map((option) => String(option)) : [];
  } catch {
    return [];
  }
}

function answerLabel(question: QuizQuestion, value: string | string[] | undefined | null): string {
  if (value === undefined || value === null || value === '') return 'Not answered';
  const answer = Array.isArray(value) ? value[0] : value;
  if (question.question_type === 'multiple_choice') {
    const options = parseOptions(question);
    const index = Number(answer);
    return Number.isInteger(index) && options[index] ? options[index] : String(answer);
  }
  if (question.question_type === 'true_false') {
    return String(answer).toLowerCase() === 'true' ? 'True' : 'False';
  }
  return String(answer);
}

export function QuizRunner({ quiz, onExit, onGraded }: QuizRunnerProps) {
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState<QuizAttempt | null>(null);
  const startedAt = useRef<number>(Date.now());

  useEffect(() => {
    setAnswers({});
    setAttempt(null);
    setError(null);
    startedAt.current = Date.now();
  }, [quiz]);

  const total = quiz.questions.length;
  const answeredCount = quiz.questions.filter((question) => (answers[question.question_index] ?? '').trim()).length;

  const setAnswer = (index: number, value: string) => {
    setAnswers((current) => ({ ...current, [index]: value }));
  };

  const submit = async () => {
    if (answeredCount < total) {
      setError('Please answer every question before submitting.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const duration = Math.max(1, Math.round((Date.now() - startedAt.current) / 1000));
      const result = await quizzesService.submitAttempt(quiz.id, {
        answers,
        duration_seconds: duration,
      });
      setAttempt(result);
      onGraded?.(result);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (err) {
      setError(extractApiMessage(err, 'Your answers could not be submitted.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (attempt) {
    const results = [...(attempt.per_question_results ?? [])].sort(
      (a, b) => a.question_index - b.question_index,
    );
    const correctCount = results.filter((result) => result.correct).length;
    const score = Math.round(attempt.score_percentage);

    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" leftIcon={<ArrowLeft className="h-3.5 w-3.5" />} onClick={onExit}>
          Back to quizzes
        </Button>

        <div className="grid gap-4 sm:grid-cols-3">
          <div
            className={cn(
              'rounded-2xl border p-5 text-center shadow-card sm:col-span-1',
              score >= 70 ? 'border-emerald-200 bg-emerald-50' : score >= 50 ? 'border-amber-200 bg-amber-50' : 'border-rose-200 bg-rose-50',
            )}
          >
            <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">Your score</p>
            <p className="mt-2 text-4xl font-extrabold tracking-tight text-slate-900">{formatPercent(attempt.score_percentage, 0)}</p>
            <p className="mt-1 text-xs font-semibold text-slate-600">
              {correctCount} of {results.length} correct
            </p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:col-span-2">
            <p className="text-sm font-bold text-slate-900">{quiz.title}</p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              <Badge tone="primary">{humanize(quiz.difficulty)}</Badge>
              <Badge tone="neutral">{total} questions</Badge>
              {attempt.duration_seconds ? (
                <Badge tone="info">
                  <Clock className="h-3 w-3" /> {Math.round(attempt.duration_seconds / 60)} min
                </Badge>
              ) : null}
            </div>
            <p className="mt-3 text-xs leading-relaxed text-slate-500">
              Topic mastery was updated by the backend after this attempt. Review the explanations below,
              then retake the quiz if you want a better score.
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button
                variant="secondary"
                size="sm"
                leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
                onClick={() => {
                  setAttempt(null);
                  setAnswers({});
                  startedAt.current = Date.now();
                }}
              >
                Retake this quiz
              </Button>
              <Button size="sm" onClick={onExit}>
                Choose another quiz
              </Button>
            </div>
          </div>
        </div>

        <div className="space-y-3">
          {results.map((result) => {
            const question = quiz.questions.find((item) => item.question_index === result.question_index);
            return (
              <div
                key={result.question_index}
                className={cn(
                  'rounded-2xl border bg-white p-4 shadow-card',
                  result.correct ? 'border-emerald-200' : 'border-rose-200',
                )}
              >
                <div className="flex items-start gap-3">
                  <span
                    className={cn(
                      'mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full',
                      result.correct ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700',
                    )}
                  >
                    {result.correct ? <CheckCircle2 className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-slate-800">
                      Q{result.question_index + 1}. {question?.prompt ?? 'Question'}
                    </p>
                    <div className="mt-2 grid gap-2 text-xs sm:grid-cols-2">
                      <p className={cn('rounded-lg px-3 py-2', result.correct ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800')}>
                        <span className="font-semibold">Your answer: </span>
                        {question ? answerLabel(question, result.student_answer) : String(result.student_answer)}
                      </p>
                      <p className="rounded-lg bg-slate-50 px-3 py-2 text-slate-700">
                        <span className="font-semibold">Correct answer: </span>
                        {question ? answerLabel(question, result.correct_answer) : String(result.correct_answer)}
                      </p>
                    </div>
                    {result.explainer ? (
                      <p className="mt-2 rounded-lg border border-slate-100 bg-slate-50/60 px-3 py-2 text-xs leading-relaxed text-slate-600">
                        <span className="font-semibold text-slate-700">Why: </span>
                        {result.explainer}
                      </p>
                    ) : null}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <Button variant="ghost" size="sm" leftIcon={<ArrowLeft className="h-3.5 w-3.5" />} onClick={onExit}>
        Back to quizzes
      </Button>

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-slate-900">{quiz.title}</h2>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              <Badge tone="primary">{humanize(quiz.difficulty)}</Badge>
              <Badge tone="neutral">{total} questions</Badge>
            </div>
          </div>
          <Badge tone={answeredCount === total ? 'success' : 'warning'}>
            {answeredCount}/{total} answered
          </Badge>
        </div>
        <div className="mt-4">
          <ProgressBar value={answeredCount} max={total} label="Answer progress" />
        </div>
      </div>

      {error ? (
        <Alert tone="danger" onDismiss={() => setError(null)}>
          {error}
        </Alert>
      ) : null}

      <div className="space-y-3">
        {quiz.questions.map((question) => {
          const options = parseOptions(question);
          const value = answers[question.question_index] ?? '';
          return (
            <fieldset key={question.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
              <legend className="sr-only">Question {question.question_index + 1}</legend>
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-semibold leading-relaxed text-slate-800">
                  <span className="mr-1.5 text-primary-600">{question.question_index + 1}.</span>
                  {question.prompt}
                </p>
                <Badge tone="neutral" className="shrink-0">
                  {humanize(question.question_type)}
                </Badge>
              </div>

              {question.question_type === 'multiple_choice' ? (
                <div className="mt-3 grid gap-2">
                  {options.map((option, index) => {
                    const selected = value === String(index);
                    return (
                      <label
                        key={index}
                        className={cn(
                          'flex cursor-pointer items-start gap-2.5 rounded-xl border px-3.5 py-2.5 text-xs transition',
                          selected
                            ? 'border-primary-300 bg-primary-50 text-primary-900'
                            : 'border-slate-200 bg-white text-slate-600 hover:border-primary-200 hover:bg-slate-50',
                        )}
                      >
                        <input
                          type="radio"
                          name={`question-${question.id}`}
                          value={index}
                          checked={selected}
                          onChange={() => setAnswer(question.question_index, String(index))}
                          className="mt-0.5 h-3.5 w-3.5 border-slate-300 text-primary-600"
                        />
                        <span>
                          <span className="mr-1 font-bold">{String.fromCharCode(65 + index)}.</span>
                          {option}
                        </span>
                      </label>
                    );
                  })}
                </div>
              ) : question.question_type === 'true_false' ? (
                <div className="mt-3 flex gap-2">
                  {['true', 'false'].map((option) => {
                    const selected = value.toLowerCase() === option;
                    return (
                      <button
                        key={option}
                        type="button"
                        onClick={() => setAnswer(question.question_index, option)}
                        className={cn(
                          'flex-1 rounded-xl border px-3 py-2.5 text-xs font-semibold transition',
                          selected
                            ? 'border-primary-300 bg-primary-50 text-primary-800'
                            : 'border-slate-200 text-slate-600 hover:border-primary-200 hover:bg-slate-50',
                        )}
                      >
                        {option === 'true' ? 'True' : 'False'}
                      </button>
                    );
                  })}
                </div>
              ) : (
                <textarea
                  aria-label={`Answer for question ${question.question_index + 1}`}
                  rows={3}
                  value={value}
                  onChange={(event) => setAnswer(question.question_index, event.target.value)}
                  placeholder="Write your short answer…"
                  className="mt-3 w-full resize-y rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm outline-none focus:border-primary-400 focus:ring-4 focus:ring-primary-100"
                />
              )}
            </fieldset>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-card">
        <p className="text-xs text-slate-500">
          {answeredCount === total
            ? 'All questions answered — ready to submit.'
            : `Answer ${total - answeredCount} more question${total - answeredCount === 1 ? '' : 's'} to submit.`}
        </p>
        <Button
          onClick={() => void submit()}
          loading={submitting}
          disabled={answeredCount < total}
          leftIcon={<Send className="h-4 w-4" />}
        >
          Submit answers
        </Button>
      </div>

      <Alert tone="info">
        <Sparkles className="mr-1 inline h-3 w-3" />
        Grading, score calculation, and topic mastery updates are performed by the backend quiz engine.
      </Alert>
    </div>
  );
}
