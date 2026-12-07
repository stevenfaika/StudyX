import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AxiosError } from 'axios';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderApp } from '@/test/utils';
import { TEST_USER } from '@/test/fixtures';

const auth = vi.hoisted(() => ({
  getProfile: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  updateProfile: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));

function authError(status: number, detail: string): AxiosError {
  return new AxiosError(
    'Request failed',
    'ERR_BAD_REQUEST',
    undefined,
    undefined,
    {
      status,
      statusText: 'Error',
      data: { detail, error_code: 'AUTH_INVALID' },
      headers: {},
      config: {} as never,
    },
  );
}

describe('Login and registration form', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
  });

  it('validates required fields and formats', async () => {
    const user = userEvent.setup();
    renderApp('/login');
    await screen.findByText('Welcome back');

    await user.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByText('Email is required.')).toBeInTheDocument();
    expect(screen.getByText('Password is required.')).toBeInTheDocument();

    await user.type(screen.getByLabelText(/^Email/), 'not-an-email');
    await user.type(screen.getByLabelText(/^Password/), '123');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Enter a valid email address.')).toBeInTheDocument();
    expect(screen.getByText('Password must be at least 6 characters.')).toBeInTheDocument();
    expect(auth.login).not.toHaveBeenCalled();
  });

  it('signs in with valid credentials and leaves the auth page', async () => {
    const user = userEvent.setup();
    auth.login.mockResolvedValue({ access_token: 'jwt-token', token_type: 'bearer' });
    renderApp('/login');
    await screen.findByText('Welcome back');

    await user.type(screen.getByLabelText(/^Email/), 'student@university.edu');
    await user.type(screen.getByLabelText(/^Password/), 'secret123');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(auth.login).toHaveBeenCalledWith({
      email: 'student@university.edu',
      password: 'secret123',
    });
    expect(await screen.findByText(/Good (morning|afternoon|evening), Alex/)).toBeInTheDocument();
    expect(localStorage.getItem('studyx.auth.token')).toBe('jwt-token');
  });

  it('shows the backend error message when authentication fails', async () => {
    const user = userEvent.setup();
    auth.login.mockRejectedValue(authError(401, 'Invalid email or password.'));
    renderApp('/login');
    await screen.findByText('Welcome back');

    await user.type(screen.getByLabelText(/^Email/), 'student@university.edu');
    await user.type(screen.getByLabelText(/^Password/), 'wrongpass');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Invalid email or password.')).toBeInTheDocument();
    expect(localStorage.getItem('studyx.auth.token')).toBeNull();
  });

  it('validates registration confirmation passwords', async () => {
    const user = userEvent.setup();
    renderApp('/register');
    await screen.findByText('Create your StudyX account');

    await user.type(screen.getByLabelText(/^Email/), 'new@university.edu');
    await user.type(screen.getByLabelText(/^Password/), 'secret123');
    await user.type(screen.getByLabelText(/^Confirm password/), 'different');
    await user.click(screen.getByRole('button', { name: 'Create account' }));

    expect(await screen.findByText('Passwords do not match.')).toBeInTheDocument();
    expect(auth.register).not.toHaveBeenCalled();
  });
});
