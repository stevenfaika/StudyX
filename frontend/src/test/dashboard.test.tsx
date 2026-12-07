import { screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderApp, setLoggedIn } from '@/test/utils';
import { emptyDashboard, sampleDocument, TEST_USER } from '@/test/fixtures';
import type { DashboardOverview } from '@/services/dashboard.service';

const auth = vi.hoisted(() => ({
  getProfile: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  updateProfile: vi.fn(),
}));

const dashboard = vi.hoisted(() => ({
  getOverview: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));
vi.mock('@/services/dashboard.service', () => ({ dashboardService: dashboard }));

function populatedOverview(): DashboardOverview {
  return {
    ...emptyDashboard(),
    documents: {
      items: [sampleDocument],
      meta: { page: 1, page_size: 5, total: 3, total_pages: 1 },
    },
    notes: {
      items: [],
      meta: { page: 1, page_size: 5, total: 2, total_pages: 1 },
    },
    flashcardSets: {
      items: [
        {
          id: 1,
          title: 'Biology',
          source_document_id: null,
          source_notes_id: null,
          created_at: '2026-02-01T10:00:00Z',
          card_count: 12,
        },
      ],
      meta: { page: 1, page_size: 100, total: 1, total_pages: 1 },
    },
    dueCards: [],
    attempts: {
      items: [],
      meta: { page: 1, page_size: 20, total: 2, total_pages: 1 },
    },
    progress: {
      mastery_trend: [{ topic: 'algebra', mastery: 65 }],
      retention_rate: 65,
      avg_quiz_score: 80,
      total_flashcards_studied: 0,
    },
    week: {
      '2026-02-03': [
        {
          id: 1,
          task_date: '2026-02-03',
          task_type: 'review_notes',
          target_id: null,
          title: 'Review cell structure',
          duration_minutes: 25,
          status: 'completed',
          completed_at: '2026-02-03T12:00:00Z',
        },
        {
          id: 2,
          task_date: '2026-02-03',
          task_type: 'review_notes',
          target_id: null,
          title: 'Review mitosis',
          duration_minutes: 25,
          status: 'pending',
          completed_at: null,
        },
      ],
    },
  };
}

describe('Dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
  });

  it('shows real statistics returned by the backend', async () => {
    setLoggedIn();
    dashboard.getOverview.mockResolvedValue(populatedOverview());
    renderApp('/dashboard');

    expect(await screen.findByText('Study documents')).toBeInTheDocument();
    expect(await screen.findByText('80.0%')).toBeInTheDocument();
    expect(await screen.findByText('Review mitosis')).toBeInTheDocument();
    expect(screen.getByText('of 2 scheduled this week')).toBeInTheDocument();
    expect(screen.getByText('Ask StudyX')).toBeInTheDocument();
  });

  it('shows a clear empty state when no study data exists', async () => {
    setLoggedIn();
    dashboard.getOverview.mockResolvedValue(emptyDashboard());
    renderApp('/dashboard');

    expect(await screen.findByText('Your workspace is empty')).toBeInTheDocument();
    expect(screen.getByText('No activity recorded yet')).toBeInTheDocument();
    expect(screen.getByText('No pending tasks')).toBeInTheDocument();
    expect(screen.getByText('No recent activity')).toBeInTheDocument();
  });

  it('surfaces a non-blocking warning when a dashboard source fails', async () => {
    setLoggedIn();
    dashboard.getOverview.mockResolvedValue({
      ...emptyDashboard(),
      errors: ['planner: Cannot reach the StudyX backend.'],
    });
    renderApp('/dashboard');

    expect(await screen.findByText(/Some dashboard panels could not load/)).toBeInTheDocument();
    expect(screen.getByText(/planner:/)).toBeInTheDocument();
  });
});
