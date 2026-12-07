/** Harness Engineering API (Step 10). */
import { api } from './api';

export type HarnessCategory =
  | 'routing'
  | 'skills'
  | 'tools'
  | 'memory'
  | 'security'
  | 'output'
  | 'regression';

export type HarnessStatus = 'passed' | 'failed' | 'skipped';
export type HarnessRunState = 'queued' | 'running' | 'completed' | 'failed';

export interface HarnessAssertion {
  name: string;
  passed: boolean;
  detail: string;
}

export interface HarnessScenarioResult {
  scenario_id: string;
  name: string;
  category: HarnessCategory;
  description: string;
  expected: string;
  actual: string;
  status: HarnessStatus;
  assertions: HarnessAssertion[];
  duration_ms: number;
  error: string | null;
  skip_reason: string | null;
  tags: string[];
}

export interface HarnessCategoryStats {
  total: number;
  passed: number;
  failed: number;
  skipped: number;
  pass_rate: number | null;
}

export interface HarnessMetrics {
  total_scenarios: number;
  passed: number;
  failed: number;
  skipped: number;
  executed: number;
  pass_rate: number | null;
  average_duration_ms: number | null;
  intent_routing_accuracy: number | null;
  skill_execution_success_rate: number | null;
  tool_execution_success_rate: number | null;
  memory_retrieval_success_rate: number | null;
  response_validation_success_rate: number | null;
  security_test_pass_rate: number | null;
  categories: Record<string, HarnessCategoryStats>;
}

export interface HarnessRunSummary {
  run_id: string;
  started_at: string;
  finished_at: string;
  provider_mode: string;
  environment: Record<string, unknown>;
  selection: Record<string, unknown>;
  status: HarnessRunState | string;
  error: string | null;
  summary: { total: number; passed: number; failed: number; skipped: number };
  metrics: HarnessMetrics;
  results: HarnessScenarioResult[];
}

export interface HarnessRunRecord {
  run_id: string;
  status: HarnessRunState | string;
  selection: Record<string, unknown>;
  started_at: string;
  finished_at?: string | null;
  error?: string | null;
  summary?: { total: number; passed: number; failed: number; skipped: number } | null;
  metrics?: HarnessMetrics | null;
  provider_mode?: string | null;
}

export interface HarnessSelection {
  suite?: 'all';
  category?: HarnessCategory;
  scenario?: string;
}

export interface HarnessStartResponse {
  run_id: string;
  status: string;
  selection: Record<string, unknown>;
}

export async function startRun(selection: HarnessSelection): Promise<HarnessStartResponse> {
  const { data } = await api.post<HarnessStartResponse>('/api/v1/harness/run', selection);
  return data;
}

export async function listRuns(limit = 20): Promise<HarnessRunRecord[]> {
  const { data } = await api.get<{ runs: HarnessRunRecord[] }>('/api/v1/harness/runs', {
    params: { limit },
  });
  return data.runs;
}

export async function getRun(runId: string): Promise<HarnessRunSummary> {
  const { data } = await api.get<HarnessRunSummary>(`/api/v1/harness/runs/${runId}`);
  return data;
}

export async function getReport(runId: string): Promise<string> {
  const { data } = await api.get<string>(`/api/v1/harness/runs/${runId}/report`, {
    responseType: 'text',
    transformResponse: [(value) => value],
  });
  return data;
}

export const harnessService = {
  startRun,
  listRuns,
  getRun,
  getReport,
};

export default harnessService;
