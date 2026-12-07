import { fireEvent, screen, waitFor, within } from '@testing-library/react';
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

const documents = vi.hoisted(() => ({
  list: vi.fn(),
  get: vi.fn(),
  upload: vi.fn(),
  remove: vi.fn(),
  download: vi.fn(),
}));

vi.mock('@/services/auth.service', () => ({ authService: auth }));
vi.mock('@/services/documents.service', () => ({ documentsService: documents }));

const EMPTY_PAGE = {
  items: [],
  meta: { page: 1, page_size: 20, total: 0, total_pages: 0 },
};

describe('My Documents', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.getProfile.mockResolvedValue(TEST_USER);
    documents.list.mockResolvedValue(EMPTY_PAGE);
  });

  it('shows an empty state and the supported upload types', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/documents');

    expect(await screen.findByText('No documents uploaded yet')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Upload document' }));
    expect(await screen.findByText('Upload a study document')).toBeInTheDocument();
    expect(screen.getByText(/Supported: PDF \(text-based\)/)).toBeInTheDocument();
  });

  it('rejects unsupported file types before calling the API', async () => {
    setLoggedIn();
    const user = userEvent.setup();
    renderApp('/documents');

    await screen.findByText('No documents uploaded yet');
    await user.click(screen.getByRole('button', { name: 'Upload document' }));

    const input = screen.getByLabelText('Choose a document file');
    const badFile = new File(['MZ'], 'virus.exe', { type: 'application/octet-stream' });
    fireEvent.change(input, { target: { files: [badFile] } });

    expect(await screen.findByText(/Unsupported file type/)).toBeInTheDocument();
    expect(documents.upload).not.toHaveBeenCalled();
    expect(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Upload document' }),
    ).toBeDisabled();
  });

  it('surfaces a backend error when the document list fails', async () => {
    setLoggedIn();
    documents.list.mockRejectedValue(new Error('Documents service is offline'));
    renderApp('/documents');

    expect(await screen.findByText('Documents service is offline')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('filters the loaded documents with the search box', async () => {
    setLoggedIn();
    documents.list.mockResolvedValue({
      items: [
        {
          id: 1,
          user_id: 1,
          filename: 'biology-notes.pdf',
          course_tag: 'BIO-201',
          topic_tags: 'cells',
          file_size_bytes: 1000,
          mime_type: 'application/pdf',
          word_count: 50,
          created_at: '2026-02-01T10:00:00Z',
        },
      ],
      meta: { page: 1, page_size: 20, total: 1, total_pages: 1 },
    });
    const user = userEvent.setup();
    renderApp('/documents');

    expect(await screen.findByText('biology-notes.pdf')).toBeInTheDocument();
    await user.type(screen.getByLabelText('Search my documents'), 'zzz');
    await waitFor(() => {
      expect(screen.queryByText('biology-notes.pdf')).not.toBeInTheDocument();
    });
  });
});
