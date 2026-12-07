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

const agent = vi.hoisted(() => ({
  chat: vi.fn(),
  listSkills: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));
vi.mock('@/services/agent.service', () => ({ agentService: agent }));

const AGENT_RESPONSE = {
  success: true,
  request_id: 'req-1',
  intent: 'homework_help',
  selected_skill: 'homework_helper',
  provider: 'mock',
  response: 'An array is an indexed collection of values.\n\n- It stores items in order.',
  tools_used: ['calculator'],
  execution_time_ms: 42,
  status: 'success',
  warnings: ['Mock provider is active.'],
};

describe('AI Study Assistant', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
    agent.listSkills.mockResolvedValue([]);
    agent.chat.mockResolvedValue(AGENT_RESPONSE);
  });

  it('prevents sending empty messages', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/assistant');
    await screen.findByText('How can StudyX help you study?');

    const sendButton = screen.getByRole('button', { name: 'Send' });
    expect(sendButton).toBeDisabled();

    await user.type(screen.getByLabelText('Message the AI study assistant'), '   ');
    expect(sendButton).toBeDisabled();
    expect(agent.chat).not.toHaveBeenCalled();
  });

  it('sends a message and displays the agent response with metadata', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/assistant');
    await screen.findByText('How can StudyX help you study?');

    await user.type(
      screen.getByLabelText('Message the AI study assistant'),
      'Explain what an array is',
    );
    await user.click(screen.getByRole('button', { name: 'Send' }));

    expect(await screen.findByText(/An array is an indexed collection/)).toBeInTheDocument();
    expect(agent.chat).toHaveBeenCalledWith(
      expect.objectContaining({ message: 'Explain what an array is' }),
    );
    expect(screen.getByText('Intent: Homework Help')).toBeInTheDocument();
    expect(screen.getByText('Skill: Homework Helper')).toBeInTheDocument();
    expect(screen.getByText('calculator')).toBeInTheDocument();
    expect(screen.getByText(/deterministic/)).toBeInTheDocument();
    expect(screen.getByText(/Mock provider is active/)).toBeInTheDocument();
  });

  it('shows an error bubble and a retry action when the agent fails', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    agent.chat.mockRejectedValue(new Error('Agent service exploded'));
    renderApp('/assistant');
    await screen.findByText('How can StudyX help you study?');

    await user.type(screen.getByLabelText('Message the AI study assistant'), 'Hello');
    await user.click(screen.getByRole('button', { name: 'Send' }));

    expect(await screen.findByText('Agent service exploded')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument();
  });

  it('clears the conversation on request', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/assistant');
    await screen.findByText('How can StudyX help you study?');

    await user.type(screen.getByLabelText('Message the AI study assistant'), 'Hello');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    await screen.findByText(/An array is an indexed collection/);

    await user.click(screen.getByRole('button', { name: 'Clear conversation' }));
    expect(await screen.findByText('How can StudyX help you study?')).toBeInTheDocument();
    expect(screen.queryByText(/An array is an indexed collection/)).not.toBeInTheDocument();
  });
});
