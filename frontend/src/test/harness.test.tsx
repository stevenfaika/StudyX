import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderApp, setLoggedIn } from '@/test/utils';
import { TEST_USER } from '@/test/fixtures';
import type { HarnessRunSummary } from '@/services/harness.service';

const auth = vi.hoisted(() => ({
  getProfile: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  updateProfile: vi.fn(),
}));

const harness = vi.hoisted(() => ({
  listRuns: vi.fn(),
  getRun: vi.fn(),
  startRun: vi.fn(),
  getReport: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));
vi.mock('@/services/harness.service', () => ({ harnessService: harness, default: harness }));

function summary(): HarnessRunSummary {
  return {
    run_id: 'harness-20261205T000000Z-001',
    started_at: '2026-12-05T00:00:00+00:00',
    finished_at: '2026-12-05T00:00:10+00:00',
    provider_mode: 'mock',
    environment: { python: '3.13' },
    selection: { suite: 'all' },
    status: 'completed',
    error: null,
    summary: { total: 2, passed: 1, failed: 1, skipped: 0 },
    metrics: {
      total_scenarios: 2,
      passed: 1,
      failed: 1,
      skipped: 0,
      executed: 2,
      pass_rate: 50,
      average_duration_ms: 120,
      intent_routing_accuracy: 100,
      skill_execution_success_rate: null,
      tool_execution_success_rate: null,
      memory_retrieval_success_rate: null,
      response_validation_success_rate: null,
      security_test_pass_rate: null,
      categories: {
        routing: { total: 2, passed: 1, failed: 1, skipped: 0, pass_rate: 50 },
      },
    },
    results: [
      {
        scenario_id: 'correct_homework_skill_routing',
        name: 'Homework routes correctly',
        category: 'routing',
        description: 'demo',
        expected: 'homework_helper',
        actual: 'homework_helper',
        status: 'passed',
        assertions: [{ name: 'intent', passed: true, detail: '' }],
        duration_ms: 10,
        error: null,
        skip_reason: null,
        tags: [],
      },
      {
        scenario_id: 'broken_scenario',
        name: 'Broken scenario',
        category: 'routing',
        description: 'demo',
        expected: 'pass',
        actual: 'failed',
        status: 'failed',
        assertions: [{ name: 'intent', passed: false, detail: 'expected=x actual=y' }],
        duration_ms: 12,
        error: 'Assertion failed',
        skip_reason: null,
        tags: [],
      },
    ],
  };
}

describe('Harness dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
  });

  it('renders real metrics and scenario details from the backend', async () => {
    setLoggedIn();
    harness.listRuns.mockResolvedValue([
      {
        run_id: 'harness-20261205T000000Z-001',
        status: 'completed',
        selection: { suite: 'all' },
        started_at: '2026-12-05T00:00:00+00:00',
        summary: { total: 2, passed: 1, failed: 1, skipped: 0 },
        metrics: summary().metrics,
        provider_mode: 'mock',
      },
    ]);
    harness.getRun.mockResolvedValue(summary());

    renderApp('/harness');

    expect(await screen.findByText('Evaluation Dashboard')).toBeInTheDocument();
    expect((await screen.findAllByText('50.00%')).length).toBeGreaterThan(0);
    expect(await screen.findByText('Broken scenario')).toBeInTheDocument();
    expect(screen.getByText(/Provider: mock/)).toBeInTheDocument();
    expect(screen.getByText('Run all scenarios')).toBeInTheDocument();
  });

  it('shows an honest empty state when no runs exist', async () => {
    setLoggedIn();
    harness.listRuns.mockResolvedValue([]);

    renderApp('/harness');

    expect(await screen.findByText('No evaluation runs yet')).toBeInTheDocument();
    expect(screen.getByText('No reports have been generated yet.')).toBeInTheDocument();
  });

  it('starts a run and shows the completed result', async () => {
    setLoggedIn();
    harness.listRuns.mockResolvedValue([]);
    harness.startRun.mockResolvedValue({
      run_id: 'harness-20261205T000000Z-002',
      status: 'queued',
      selection: { suite: 'all' },
    });
    harness.getRun.mockResolvedValue({ ...summary(), run_id: 'harness-20261205T000000Z-002' });

    renderApp('/harness');
    await screen.findByText('No evaluation runs yet');
    await userEvent.click(screen.getByText('Run all scenarios'));

    await waitFor(() => expect(harness.startRun).toHaveBeenCalledWith({ suite: 'all' }));
    expect(await screen.findByText(/Scenario results/)).toBeInTheDocument();
  });

  it('surfaces an authorization or execution error', async () => {
    setLoggedIn();
    harness.listRuns.mockResolvedValue([]);
    harness.startRun.mockRejectedValue({
      response: { data: { detail: 'Harness execution is restricted to authorized administrators.' } },
      isAxiosError: true,
    });

    renderApp('/harness');
    await screen.findByText('No evaluation runs yet');
    await userEvent.click(screen.getByText('Run all scenarios'));

    expect(
      await screen.findByText(/Harness execution is restricted to authorized administrators/),
    ).toBeInTheDocument();
  });
});
