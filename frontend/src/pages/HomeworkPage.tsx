import {
  AlertCircle,
  BookOpenCheck,
  GraduationCap,
  Globe,
  Lightbulb,
  Loader2,
  RotateCcw,
  Search,
  Send,
  Sparkles,
} from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { Field, Input, Select, Textarea } from '@/components/ui/Field';
import { PageHeader } from '@/components/ui/PageHeader';
import { AgentResultCard } from '@/features/agent/AgentResultCard';
import { agentService } from '@/services/agent.service';
import type { AgentChatResponse } from '@/types';
import { extractApiMessage } from '@/utils/errors';

const SUBJECTS = [
  'Mathematics',
  'Physics',
  'Chemistry',
  'Biology',
  'Computer Science',
  'Economics',
  'History',
  'Literature',
  'Other',
];

const DIFFICULTIES = [
  { value: 'easy', label: 'Easy — introductory level' },
  { value: 'medium', label: 'Medium — standard course level' },
  { value: 'hard', label: 'Hard — advanced / exam level' },
];

interface HomeworkForm {
  problem: string;
  subject: string;
  difficulty: string;
  stepByStep: boolean;
  hintOnly: boolean;
  documentQuery: string;
  useWeb: boolean;
  webQuery: string;
}

export function HomeworkPage() {
  const [response, setResponse] = useState<AgentChatResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<HomeworkForm>({
    defaultValues: {
      problem: '',
      subject: 'Mathematics',
      difficulty: 'medium',
      stepByStep: true,
      hintOnly: false,
      documentQuery: '',
      useWeb: false,
      webQuery: '',
    },
    mode: 'onBlur',
  });

  const hintOnly = watch('hintOnly');
  const useWeb = watch('useWeb');
  const problemValue = watch('problem') ?? '';

  const onSubmit = handleSubmit(async (values) => {
    setSubmitting(true);
    setError(null);
    setResponse(null);

    const contextLines = [
      `Homework help request. Subject: ${values.subject}. Difficulty: ${values.difficulty}.`,
      values.problem.trim(),
    ];
    if (!values.stepByStep) {
      contextLines.push('Give a short final answer without a step-by-step walkthrough.');
    }
    if (values.hintOnly) {
      contextLines.push('I want hints only — please do not reveal the final answer.');
    }

    try {
      const result = await agentService.chat({
        message: contextLines.join('\n'),
        options: {
          hint_only: values.hintOnly,
          ...(values.documentQuery.trim() ? { document_query: values.documentQuery.trim() } : {}),
          ...(values.useWeb ? { use_web: true, web_query: values.webQuery.trim() || values.problem.trim() } : {}),
        },
      });
      setResponse(result);
    } catch (err) {
      setError(extractApiMessage(err, 'The homework assistant could not answer right now.'));
    } finally {
      setSubmitting(false);
    }
  });

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Step-by-step tutoring"
        title="Homework Helper"
        subtitle="Describe a problem and receive an explanation from the StudyX agent, with calculator, document search, and optional web search tools."
      />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
        <Card>
          <CardHeader
            title="Describe your homework problem"
            description="The agent saves a homework session and explains its reasoning."
            actions={
              <Button
                variant="ghost"
                size="sm"
                leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
                onClick={() => {
                  reset();
                  setResponse(null);
                  setError(null);
                }}
                disabled={submitting}
              >
                Reset
              </Button>
            }
          />
          <form onSubmit={onSubmit} className="space-y-4 p-5 pt-4" noValidate>
            <Field
              label="Problem"
              htmlFor="problem"
              required
              error={errors.problem?.message}
              hint={`${problemValue.length}/5000 characters — include the full question and any given values.`}
            >
              <Textarea
                id="problem"
                rows={7}
                maxLength={5000}
                placeholder="Example: A ball is thrown upward at 12 m/s. How long does it take to reach its highest point? Use g = 9.8 m/s²."
                invalid={Boolean(errors.problem)}
                {...register('problem', {
                  required: 'Please describe your homework problem.',
                  minLength: { value: 5, message: 'Please add a little more detail (at least 5 characters).' },
                  maxLength: { value: 5000, message: 'Please keep the problem under 5000 characters.' },
                })}
              />
            </Field>

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Subject" htmlFor="subject" hint="Sent as context — the agent also detects the subject itself.">
                <Select id="subject" {...register('subject')}>
                  {SUBJECTS.map((subject) => (
                    <option key={subject} value={subject}>
                      {subject}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Difficulty" htmlFor="difficulty" hint="Calibrates how much explanation is included.">
                <Select id="difficulty" {...register('difficulty')}>
                  {DIFFICULTIES.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </Select>
              </Field>
            </div>

            <fieldset className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50/50 px-4 py-3">
              <legend className="px-1 text-xs font-semibold text-slate-700">Explanation preferences</legend>
              <label className="flex items-start gap-2.5 text-xs text-slate-600">
                <input type="checkbox" className="mt-0.5 h-4 w-4 rounded border-slate-300 text-primary-600" {...register('stepByStep')} />
                <span>
                  <span className="font-semibold text-slate-700">Step-by-step explanation</span>
                  <span className="block text-[11px] text-slate-400">
                    Show each reasoning step instead of only the final answer.
                  </span>
                </span>
              </label>
              <label className="flex items-start gap-2.5 text-xs text-slate-600">
                <input type="checkbox" className="mt-0.5 h-4 w-4 rounded border-slate-300 text-primary-600" {...register('hintOnly')} />
                <span>
                  <span className="font-semibold text-slate-700">Hints only</span>
                  <span className="block text-[11px] text-slate-400">
                    Receive progressive hints without the final answer.
                  </span>
                </span>
              </label>
            </fieldset>

            <div className="grid gap-4 sm:grid-cols-2">
              <Field
                label="Search my documents (optional)"
                htmlFor="documentQuery"
                hint="Uses the DocumentSearchTool against your own uploads only."
              >
                <Input
                  id="documentQuery"
                  placeholder="e.g. projectile motion lecture notes"
                  {...register('documentQuery')}
                />
              </Field>
              <div className="space-y-2">
                <label className="flex items-start gap-2.5 rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-600">
                  <input type="checkbox" className="mt-0.5 h-4 w-4 rounded border-slate-300 text-primary-600" {...register('useWeb')} />
                  <span>
                    <span className="font-semibold text-slate-700">Use web search</span>
                    <span className="block text-[11px] text-slate-400">
                      Only works if the backend has a search provider configured.
                    </span>
                  </span>
                </label>
                {useWeb ? (
                  <Input
                    aria-label="Web search query"
                    placeholder="Web search query (defaults to the problem)"
                    {...register('webQuery')}
                  />
                ) : null}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 pt-1">
              <Button type="submit" loading={submitting} leftIcon={<Sparkles className="h-4 w-4" />}>
                Explain this problem
              </Button>
              <span className="text-[11px] text-slate-400">
                Routed to <code className="rounded bg-slate-100 px-1 py-0.5">POST /api/v1/agent/chat</code>
              </span>
            </div>
          </form>
        </Card>

        <div className="space-y-5">
          {error ? (
            <Alert tone="danger" title="Could not get an explanation" onDismiss={() => setError(null)}>
              {error}
            </Alert>
          ) : null}

          {submitting ? (
            <Card className="flex min-h-[280px] flex-col items-center justify-center gap-3 p-8 text-center">
              <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary-50 text-primary-600">
                <Loader2 className="h-6 w-6 animate-spin" />
              </span>
              <p className="text-sm font-semibold text-slate-800">Working through your problem…</p>
              <p className="max-w-xs text-xs text-slate-500">
                The agent may call the calculator, search your documents, or look up a web source
                before writing the explanation.
              </p>
            </Card>
          ) : response ? (
            <AgentResultCard
              response={response}
              title="Homework explanation"
              description={hintOnly ? 'Hints-only mode was requested.' : 'Full explanation with reasoning.'}
            />
          ) : (
            <Card className="p-5">
              <div className="flex items-center gap-2 text-primary-600">
                <GraduationCap className="h-4 w-4" />
                <p className="text-xs font-bold uppercase tracking-wide">How it works</p>
              </div>
              <ul className="mt-3 space-y-3 text-xs leading-relaxed text-slate-600">
                <li className="flex gap-2">
                  <BookOpenCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                  The message is routed to the <strong>HomeworkHelperSkill</strong> by the intent classifier.
                </li>
                <li className="flex gap-2">
                  <Search className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-500" />
                  Arithmetic is verified with the safe <strong>CalculatorTool</strong> when relevant.
                </li>
                <li className="flex gap-2">
                  <Globe className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-500" />
                  Document and web tools are only called when you enable them.
                </li>
                <li className="flex gap-2">
                  <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
                  The response shows the detected intent, skill, tools, and provider — no hidden steps.
                </li>
              </ul>
              <Alert tone="info" className="mt-4">
                Homework answers are AI-generated guidance. Always verify the result before submitting
                graded work.
              </Alert>
            </Card>
          )}

          {!submitting && !response ? (
            <Alert tone="info" title="Web search availability">
              <AlertCircle className="mr-1 inline h-3 w-3" />
              The default backend configuration has <strong>no web search provider</strong>. If you enable
              it, the agent will honestly report that the provider is unavailable instead of inventing
              sources.
            </Alert>
          ) : null}
        </div>
      </div>
    </div>
  );
}
