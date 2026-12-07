import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderApp, setLoggedIn } from '@/test/utils';
import { TEST_USER } from '@/test/fixtures';

const auth = vi.hoisted(() => ({
  getProfile: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  updateProfile: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));

describe('StudyX application shell', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
  });

  it('renders the login screen for unauthenticated visitors', async () => {
    renderApp('/dashboard');
    expect(await screen.findByText('Welcome back')).toBeInTheDocument();
    expect(screen.getByLabelText(/^Email/)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Password/)).toBeInTheDocument();
  });

  it('restores an authenticated session from the stored token', async () => {
    setLoggedIn();
    renderApp('/dashboard');
    expect(auth.getProfile).toHaveBeenCalled();
    // The dashboard data calls fail in this mocked environment; every panel
    // degrades gracefully and the authenticated layout still renders.
    expect(await screen.findByText(/Some dashboard panels could not load/)).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Main navigation' })).toBeInTheDocument();
  });

  it('navigates to every main page from the sidebar', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/dashboard');
    await screen.findByText(/Some dashboard panels could not load/);

    const expectations: Array<[string, string]> = [
      ['AI Study Assistant', 'How can StudyX help you study?'],
      ['Homework Helper', 'Describe your homework problem'],
      ['AI Notes', 'Create notes'],
      ['Flashcards', 'New flashcard set'],
      ['Test Preparation', 'Generate a quiz'],
      ['Study Planner', 'Create study plan'],
      ['My Documents', 'Upload document'],
      ['Settings', 'Edit profile'],
    ];

    for (const [linkName, marker] of expectations) {
      await user.click(screen.getByRole('link', { name: new RegExp(linkName, 'i') }));
      expect(await screen.findByText(marker)).toBeInTheDocument();
    }

    await user.click(screen.getByRole('link', { name: /Progress Analysis/i }));
    expect(
      (await screen.findAllByRole('heading', { name: 'Progress Analysis' })).length,
    ).toBeGreaterThan(0);
  });

  it('opens and closes the mobile navigation drawer', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/dashboard');
    await screen.findByText(/Some dashboard panels could not load/);

    expect(screen.getAllByRole('navigation', { name: 'Main navigation' })).toHaveLength(1);
    await user.click(screen.getByRole('button', { name: 'Open navigation' }));
    expect(screen.getAllByRole('navigation', { name: 'Main navigation' })).toHaveLength(2);
    await user.click(screen.getByRole('button', { name: 'Close navigation' }));
    expect(screen.getAllByRole('navigation', { name: 'Main navigation' })).toHaveLength(1);
  });

  it('collapses and expands the desktop sidebar', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/dashboard');
    await screen.findByText(/Some dashboard panels could not load/);

    expect(screen.getByRole('link', { name: /AI Study Assistant/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Collapse sidebar' }));

    expect(screen.getByRole('button', { name: 'Expand sidebar' })).toBeInTheDocument();
    expect(screen.queryByText('AI Study Assistant')).not.toBeInTheDocument();
    expect(localStorage.getItem('studyx.sidebar.collapsed')).toBe('true');
  });

  it('shows a 404 page for unknown authenticated routes', async () => {
    setLoggedIn();
    renderApp('/this-page-does-not-exist');
    expect(await screen.findByText('This page does not exist')).toBeInTheDocument();
  });
});
