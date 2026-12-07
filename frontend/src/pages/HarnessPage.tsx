import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  FlaskConical,
  ListChecks,
  MinusCircle,
  Play,
  ShieldCheck,
  Timer,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { PageHeader } from '@/components/ui/PageHeader';
import { Skeleton } from '@/components/ui/Spinner';
import { StatCard } from '@/components/ui/StatCard';
import {
  harnessService,
  type HarnessCategory,
  type HarnessMetrics,
  type HarnessRunRecord,
  type HarnessRunSummary,
  type HarnessScenarioResult,
} from '@/services/harness.service';
import { extractApiMessage } from '@/utils/errors';

const CATEGORIES: { key: HarnessCategory; label: string }[] = [
  { key: 'routing', label: 'Routing' },
  { key: 'skills', label: 'Skills' },
  { key: 'tools', label: 'Tools' },
  { key: 'memory', label: 'Memory' },
  { key: 'security', label: 'Security' },
  { key: 'output', label: 'Output' },
  { key: 'regression', label: 'Regression' },
];

const TERMINAL_STATES = new Set(['completed', 'failed']);

function delay(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function percent(value: number | null | undefined): string {
  return value === null || value === undefined ? 'unavailable' : `${value.toFixed(2)}%`;
}

function statusTone(status: string): 'success' | 'danger' | 'neutral' {
  if (status === 'passed' || status === 'completed') return 'success';
  if (status === 'failed') return 'danger';
  return 'neutral';
}

export function HarnessPage() {
  const [runs, setRuns] = useState<HarnessRunRecord[]>([]);
  const [selected, setSelected] = useState<HarnessRunSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [activeAction, setActiveAction] = useState<string | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const loadRuns = useCallback(async (autoSelect = false) => {
    try {
      const list = await harnessService.listRuns(20);
      if (!mountedRef.current) return;
      setRuns(list);
      setLoadError(null);
      if (autoSelect && list.length) {
        const detail = await harnessService.getRun(list[0].run_id);
        if (mountedRef.current) setSelected(detail);
      }
    } catch (error) {
      if (mountedRef.current) setLoadError(extractApiMessage(error, 'Evaluation runs could not be loaded.'));
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRuns(true);
  }, [loadRuns]);

  const runSelection = async (
    label: string,
    selection: { suite?: 'all'; category?: HarnessCategory },
  ) => {
    setActiveAction(label);
    setActionError(null);
    try {
      const started = await harnessService.startRun(selection);
      let detail: HarnessRunSummary | null = null;
      for (let attempt = 0; attempt < 240; attempt += 1) {
        const current = await harnessService.getRun(started.run_id);
        if (TERMINAL_STATES.has(String(current.status))) {
          detail = current;
          break;
        }
        await delay(1000);
      }
      if (!detail) {
        throw new Error('The evaluation is still running. Refresh in a moment to see the result.');
      }
      if (mountedRef.current) {
        setSelected(detail);
        await loadRuns(false);
      }
    } catch (error) {
      if (mountedRef.current) {
        setActionError(extractApiMessage(error, 'The evaluation could not be started.'));
      }
    } finally {
      if (mountedRef.current) setActiveAction(null);
    }
  };

  const openRun = async (runId: string) => {
    setLoadError(null);
    try {
      const detail = await harnessService.getRun(runId);
      setSelected(detail);
    } catch (error) {
      setLoadError(extractApiMessage(error, 'That evaluation run could not be opened.'));
    }
  };

  const metrics: HarnessMetrics | null = selected?.metrics ?? runs.find((run) => run.metrics)?.metrics ?? null;
  const results = selected?.results ?? [];
  const busy = activeAction !== null;

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Harness Engineering"
        title="Evaluation Dashboard"
        subtitle="Automated, deterministic evaluation of the StudyX agent against the real orchestrator, skills, tools and security boundaries."
        actions={
          <Button
            leftIcon={<Play className="h-4 w-4" />}
            loading={activeAction === 'all'}
            disabled={busy}
            onClick={() => void runSelection('all', { suite: 'all' })}
          >
            Run all scenarios
          </Button>
        }
      />

      {actionError ? (
        <Alert tone="danger" title="Execution blocked or failed" onDismiss={() => setActionError(null)}>
          {actionError}
        </Alert>
      ) : null}

      {loadError ? <ErrorState message={loadError} onRetry={() => void loadRuns(false)} /> : null}

      <Card>
        <CardHeader
          title="Run a category"
          description="Execution is restricted to authorized administrators. Each run evaluates real application code on an isolated test database."
        />
        <div className="flex flex-wrap gap-2 px-5 pb-5 pt-2">
          {CATEGORIES.map((category) => (
            <Button
              key={category.key}
              variant="secondary"
              size="sm"
              loading={activeAction === category.key}
              disabled={busy}
              onClick={() => void runSelection(category.key, { category: category.key })}
            >
              {category.label}
            </Button>
          ))}
        </div>
      </Card>

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-28" />
          ))}
        </div>
      ) : metrics ? (
        <>
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Total scenarios"
              value={String(metrics.total_scenarios)}
              hint={selected ? `Run ${selected.run_id}` : 'Latest completed run'}
              icon={ListChecks}
              tone="primary"
            />
            <StatCard
              label="Pass rate"
              value={percent(metrics.pass_rate)}
              hint={`${metrics.passed} passed of ${metrics.executed} executed`}
              icon={CheckCircle2}
              tone="emerald"
            />
            <StatCard
              label="Failed"
              value={String(metrics.failed)}
              hint="Skipped scenarios are never counted as passed"
              icon={XCircle}
              tone="rose"
            />
            <StatCard
              label="Skipped"
              value={String(metrics.skipped)}
              hint="Unavailable services are reported honestly"
              icon={MinusCircle}
              tone="amber"
            />
          </section>

          <section className="grid gap-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
            <Card>
              <CardHeader
                title="Evaluation metrics"
                description="Rates use executed scenarios only. A missing denominator is shown as unavailable."
              />
              <div className="overflow-x-auto px-2 pb-5 pt-1">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="text-[11px] uppercase tracking-wide text-slate-400">
                      <th className="px-3 py-2">Metric</th>
                      <th className="px-3 py-2">Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {[
                      ['Intent routing accuracy', metrics.intent_routing_accuracy],
                      ['Skill execution success rate', metrics.skill_execution_success_rate],
                      ['Tool execution success rate', metrics.tool_execution_success_rate],
                      ['Memory retrieval success rate', metrics.memory_retrieval_success_rate],
                      ['Response validation success rate', metrics.response_validation_success_rate],
                      ['Security test pass rate', metrics.security_test_pass_rate],
                    ].map(([label, value]) => (
                      <tr key={String(label)}>
                        <td className="px-3 py-2 font-medium text-slate-600">{label}</td>
                        <td className="px-3 py-2 font-semibold text-slate-900">
                          {percent(value as number | null)}
                        </td>
                      </tr>
                    ))}
                    <tr>
                      <td className="px-3 py-2 font-medium text-slate-600">Average duration</td>
                      <td className="px-3 py-2 font-semibold text-slate-900">
                        {metrics.average_duration_ms === null
                          ? 'unavailable'
                          : `${metrics.average_duration_ms} ms`}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </Card>

            <Card>
              <CardHeader title="Category results" description="Pass rate per evaluation category." />
              <div className="overflow-x-auto px-2 pb-5 pt-1">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="text-[11px] uppercase tracking-wide text-slate-400">
                      <th className="px-3 py-2">Category</th>
                      <th className="px-3 py-2">Passed</th>
                      <th className="px-3 py-2">Failed</th>
                      <th className="px-3 py-2">Skipped</th>
                      <th className="px-3 py-2">Rate</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {Object.entries(metrics.categories).map(([category, stats]) => (
                      <tr key={category}>
                        <td className="px-3 py-2 font-medium capitalize text-slate-600">{category}</td>
                        <td className="px-3 py-2 text-emerald-600">{stats.passed}</td>
                        <td className="px-3 py-2 text-rose-600">{stats.failed}</td>
                        <td className="px-3 py-2 text-slate-500">{stats.skipped}</td>
                        <td className="px-3 py-2 font-semibold text-slate-900">{percent(stats.pass_rate)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </section>

          {selected ? (
            <Card>
              <CardHeader
                title={`Scenario results — ${selected.run_id}`}
                description={`Provider: ${selected.provider_mode} · Started ${selected.started_at}`}
                actions={
                  <Badge tone={statusTone(String(selected.status))}>{String(selected.status)}</Badge>
                }
              />
              <div className="space-y-2 px-5 pb-5 pt-2">
                {results.length ? (
                  results.map((result) => <ScenarioRow key={result.scenario_id} result={result} />)
                ) : (
                  <p className="text-xs text-slate-500">No scenario details are stored for this run.</p>
                )}
              </div>
            </Card>
          ) : null}
        </>
      ) : !loadError ? (
        <EmptyState
          icon={FlaskConical}
          title="No evaluation runs yet"
          description="Run the full suite or a single category to produce the first harness report. Results are real — nothing is mocked for display."
        />
      ) : null}

      <Card>
        <CardHeader
          title="Recent evaluation reports"
          description="Reports are preserved per run. Selecting one loads its real stored results."
          actions={
            <Button variant="ghost" size="sm" onClick={() => void loadRuns(false)}>
              Refresh
            </Button>
          }
        />
        <div className="px-5 pb-5 pt-1">
          {loading ? (
            <Skeleton className="h-20" />
          ) : runs.length ? (
            <ul className="divide-y divide-slate-100">
              {runs.map((run) => (
                <li key={run.run_id}>
                  <button
                    type="button"
                    onClick={() => void openRun(run.run_id)}
                    className="flex w-full flex-col gap-1 py-3 text-left transition hover:bg-slate-50 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <span className="min-w-0">
                      <span className="block truncate font-mono text-xs font-semibold text-slate-800">
                        {run.run_id}
                      </span>
                      <span className="mt-0.5 block text-[11px] text-slate-400">
                        {run.selection?.scenario
                          ? `scenario: ${String(run.selection.scenario)}`
                          : run.selection?.category
                            ? `category: ${String(run.selection.category)}`
                            : 'all scenarios'}
                        {run.provider_mode ? ` · ${run.provider_mode}` : ''}
                      </span>
                    </span>
                    <span className="flex items-center gap-2">
                      {run.summary ? (
                        <span className="text-[11px] text-slate-500">
                          {run.summary.passed}/{run.summary.total} passed
                        </span>
                      ) : null}
                      <Badge tone={statusTone(String(run.status))}>{String(run.status)}</Badge>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="py-4 text-xs text-slate-500">No reports have been generated yet.</p>
          )}
        </div>
      </Card>

      <section className="grid gap-3 sm:grid-cols-3">
        <InfoTile icon={ShieldCheck} title="Security boundaries" text="Auth, ownership isolation, injection and traversal checks run against the real API and tools." />
        <InfoTile icon={Timer} title="Deterministic by default" text="MockProvider makes runs reproducible; reports always state the provider mode used." />
        <InfoTile icon={AlertTriangle} title="Honest results" text="Skipped means a service is unavailable. It is never counted as a pass." />
      </section>
    </div>
  );
}

function ScenarioRow({ result }: { result: HarnessScenarioResult }) {
  return (
    <details className="group rounded-xl border border-slate-200/80 bg-white px-4 py-3">
      <summary className="flex cursor-pointer list-none flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <span className="min-w-0">
          <span className="block truncate text-xs font-semibold text-slate-800">{result.name}</span>
          <span className="mt-0.5 block truncate font-mono text-[11px] text-slate-400">
            {result.scenario_id} · {result.duration_ms} ms
          </span>
        </span>
        <Badge tone={statusTone(result.status)}>{result.status}</Badge>
      </summary>
      <div className="mt-3 space-y-2 border-t border-slate-100 pt-3 text-[11px] text-slate-600">
        <p><span className="font-semibold text-slate-700">Expected:</span> {result.expected}</p>
        <p><span className="font-semibold text-slate-700">Actual:</span> {result.actual || '—'}</p>
        {result.error ? (
          <p className="text-rose-600"><span className="font-semibold">Error:</span> {result.error}</p>
        ) : null}
        {result.skip_reason ? (
          <p className="text-amber-600"><span className="font-semibold">Skipped:</span> {result.skip_reason}</p>
        ) : null}
        {result.assertions.length ? (
          <ul className="space-y-1">
            {result.assertions.map((assertion) => (
              <li key={assertion.name} className="flex items-start gap-1.5">
                {assertion.passed ? (
                  <CheckCircle2 className="mt-0.5 h-3 w-3 shrink-0 text-emerald-500" />
                ) : (
                  <Activity className="mt-0.5 h-3 w-3 shrink-0 text-rose-500" />
                )}
                <span>
                  <span className="font-medium text-slate-700">{assertion.name}</span>
                  {assertion.detail ? ` — ${assertion.detail}` : ''}
                </span>
              </li>
            ))}
          </ul>
        ) : null}
      </div>
    </details>
  );
}

function InfoTile({
  icon: Icon,
  title,
  text,
}: {
  icon: typeof ShieldCheck;
  title: string;
  text: string;
}) {
  return (
    <div className="flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-card">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary-50 text-primary-600 ring-1 ring-primary-100">
        <Icon className="h-4 w-4" />
      </span>
      <div>
        <p className="text-xs font-bold text-slate-800">{title}</p>
        <p className="mt-1 text-[11px] leading-relaxed text-slate-500">{text}</p>
      </div>
    </div>
  );
}
