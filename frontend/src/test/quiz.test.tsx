import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderApp, setLoggedIn } from '@/test/utils';
import { sampleAttempt, sampleQuiz, sampleQuizDetail, TEST_USER } from '@/test/fixtures';

const auth = vi.hoisted(() => ({
  getProfile: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  updateProfile: vi.fn(),
}));

const quizzes = vi.hoisted(() => ({
  list: vi.fn(),
  get: vi.fn(),
  submitAttempt: vi.fn(),
  listAttempts: vi.fn(),
}));

const documents = vi.hoisted(() => ({
  list: vi.fn(),
  get: vi.fn(),
  upload: vi.fn(),
  remove: vi.fn(),
  download: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));
vi.mock('@/services/quizzes.service', () => ({ quizzesService: quizzes }));
vi.mock('@/services/documents.service', () => ({ documentsService: documents }));

describe('Test preparation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
    quizzes.list.mockResolvedValue({
      items: [sampleQuiz],
      meta: { page: 1, page_size: 20, total: 1, total_pages: 1 },
    });
    quizzes.listAttempts.mockResolvedValue({
      items: [],
      meta: { page: 1, page_size: 30, total: 0, total_pages: 0 },
    });
    quizzes.get.mockResolvedValue(sampleQuizDetail);
    quizzes.submitAttempt.mockResolvedValue(sampleAttempt);
    documents.list.mockResolvedValue({
      items: [],
      meta: { page: 1, page_size: 100, total: 0, total_pages: 0 },
    });
  });

  it('answers multiple-choice and true/false questions, submits, and shows the score', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/test-prep');

    await user.click(await screen.findByRole('button', { name: 'Start quiz' }));
    expect(await screen.findByText(/Which option equals x/)).toBeInTheDocument();

    const submit = screen.getByRole('button', { name: 'Submit answers' });
    expect(submit).toBeDisabled();

    await user.click(screen.getByLabelText(/Alpha/));
    await user.click(screen.getByRole('button', { name: 'True' }));
    expect(submit).toBeEnabled();

    await user.click(submit);

    expect(await screen.findByText('100%')).toBeInTheDocument();
    expect(screen.getByText('2 of 2 correct')).toBeInTheDocument();
    expect(screen.getByText(/By definition, a triangle has three sides/)).toBeInTheDocument();
    await waitFor(() => {
      expect(quizzes.submitAttempt).toHaveBeenCalledWith(
        5,
        expect.objectContaining({
          answers: { 0: '0', 1: 'true' },
        }),
      );
    });
  });

  it('renders quiz history from the backend', async () => {
    setLoggedIn();
    quizzes.listAttempts.mockResolvedValue({
      items: [sampleAttempt],
      meta: { page: 1, page_size: 30, total: 1, total_pages: 1 },
    });
    renderApp('/test-prep');

    await screen.findByRole('button', { name: 'Start quiz' });
    await userEvent.setup().click(screen.getByRole('tab', { name: /History/ }));
    expect(await screen.findByText('#91')).toBeInTheDocument();
    expect(screen.getAllByText('100%').length).toBeGreaterThan(0);
  });

  it('validates that a quiz generation request has material or a topic', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/test-prep');

    await screen.findByRole('button', { name: 'Start quiz' });
    await user.click(screen.getByRole('button', { name: 'Generate a quiz' }));
    await user.click(screen.getByRole('button', { name: 'Generate quiz' }));

    expect(
      await screen.findByText('Paste at least 20 characters of material or provide a topic.'),
    ).toBeInTheDocument();
  });
});
