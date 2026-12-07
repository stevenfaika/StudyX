import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderApp, setLoggedIn } from '@/test/utils';
import { sampleSet, sampleSetDetail, TEST_USER } from '@/test/fixtures';

const auth = vi.hoisted(() => ({
  getProfile: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  updateProfile: vi.fn(),
}));

const flashcards = vi.hoisted(() => ({
  listSets: vi.fn(),
  getSet: vi.fn(),
  listDue: vi.fn(),
  review: vi.fn(),
  removeSet: vi.fn(),
}));

const documents = vi.hoisted(() => ({
  list: vi.fn(),
  get: vi.fn(),
  upload: vi.fn(),
  remove: vi.fn(),
  download: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));
vi.mock('@/services/flashcards.service', () => ({ flashcardsService: flashcards }));
vi.mock('@/services/documents.service', () => ({ documentsService: documents }));

describe('Flashcards', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
    flashcards.listSets.mockResolvedValue({
      items: [sampleSet],
      meta: { page: 1, page_size: 12, total: 1, total_pages: 1 },
    });
    flashcards.getSet.mockResolvedValue(sampleSetDetail);
    flashcards.listDue.mockResolvedValue([]);
    flashcards.removeSet.mockResolvedValue(undefined);
    documents.list.mockResolvedValue({
      items: [],
      meta: { page: 1, page_size: 100, total: 0, total_pages: 0 },
    });
    flashcards.review.mockResolvedValue({
      ...sampleSetDetail.flashcards[1],
      box: 3,
      last_reviewed: '2026-02-04T10:00:00Z',
    });
  });

  it('opens a set, flips cards, navigates, and records a review', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/flashcards');

    await user.click(await screen.findByRole('button', { name: 'Study this set' }));
    expect(await screen.findByText('What is 2 + 2?')).toBeInTheDocument();
    expect(screen.getByText(/Card 1 of 2/)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Reveal answer' }));
    expect(screen.getByText('4')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Show question side' })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByText('What is the capital of France?')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'I knew this' }));
    await waitFor(() => {
      expect(flashcards.review).toHaveBeenCalledWith(12, true);
    });
    expect(await screen.findByText(/Marked as known/)).toBeInTheDocument();
  });

  it('shows an empty state when the student has no sets', async () => {
    setLoggedIn();
    flashcards.listSets.mockResolvedValue({
      items: [],
      meta: { page: 1, page_size: 12, total: 0, total_pages: 0 },
    });
    renderApp('/flashcards');

    expect(await screen.findByText('No flashcard sets yet')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Create your first set|New flashcard set/ }).length).toBeGreaterThan(0);
  });

  it('validates the flashcard generation form', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/flashcards');

    await screen.findByRole('button', { name: 'Study this set' });
    await user.click(screen.getByRole('button', { name: 'New flashcard set' }));
    await user.click(screen.getByRole('button', { name: 'Generate flashcards' }));

    expect(
      await screen.findByText('Paste at least 20 characters of study material.'),
    ).toBeInTheDocument();
  });
});
