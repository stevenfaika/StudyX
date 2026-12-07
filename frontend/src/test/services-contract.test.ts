import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, UNAUTHORIZED_EVENT } from '@/services/api';
import { documentsService } from '@/services/documents.service';
import { flashcardsService } from '@/services/flashcards.service';
import { plannerService } from '@/services/planner.service';

const originalAdapter = api.defaults.adapter;

afterEach(() => {
  api.defaults.adapter = originalAdapter;
});

describe('Step 8 service contracts', () => {
  it('uploads multipart FormData to POST /api/documents without forcing a boundary', async () => {
    localStorage.setItem('studyx.auth.token', 'token-123');
    let seen: { url?: string; method?: string; data?: unknown; contentType?: unknown } = {};
    const doc = {
      id: 1,
      user_id: 1,
      filename: 'notes.pdf',
      course_tag: 'BIO-201',
      topic_tags: '',
      file_size_bytes: 10,
      mime_type: 'application/pdf',
      word_count: 0,
      created_at: '2026-12-01T00:00:00Z',
    };

    api.defaults.adapter = async (config) => {
      seen = {
        url: config.url,
        method: config.method,
        data: config.data,
        contentType: config.headers?.ContentType ?? config.headers?.['Content-Type'],
      };
      return { data: doc, status: 201, statusText: 'Created', headers: {}, config };
    };

    const file = new File(['hello'], 'notes.pdf', { type: 'application/pdf' });
    const result = await documentsService.upload(file, 'BIO-201');

    expect(result).toEqual(doc);
    expect(seen.url).toBe('/api/documents');
    expect(seen.method).toBe('post');
    expect(seen.data).toBeInstanceOf(FormData);
    expect((seen.data as FormData).get('course_tag')).toBe('BIO-201');
    // The service must not force a boundary-less multipart Content-Type; the
    // browser/axios adds the correct header (with boundary) at send time.
    expect(String(seen.contentType ?? '').toLowerCase()).not.toBe('multipart/form-data');
  });

  it('uses the real flashcard card endpoints for update and delete', async () => {
    const calls: Array<{ method?: string; url?: string; data?: unknown }> = [];
    const updated = {
      id: 7,
      card_type: 'QA',
      front_text: 'New front',
      back_text: 'New back',
      box: 1,
      next_review_date: '2026-12-02',
      last_reviewed: null,
    };

    api.defaults.adapter = async (config) => {
      calls.push({ method: config.method, url: config.url, data: config.data });
      return { data: updated, status: 200, statusText: 'OK', headers: {}, config };
    };

    await flashcardsService.updateCard(7, { front_text: 'New front', back_text: 'New back' });
    await flashcardsService.removeCard(7);

    expect(calls[0]).toMatchObject({ method: 'patch', url: '/api/flashcards/7' });
    expect(JSON.parse(String(calls[0].data))).toEqual({
      front_text: 'New front',
      back_text: 'New back',
    });
    expect(calls[1]).toMatchObject({ method: 'delete', url: '/api/flashcards/7' });
  });

  it('deletes planner tasks through DELETE /api/planner/tasks/{id}', async () => {
    let seen: { method?: string; url?: string } = {};
    api.defaults.adapter = async (config) => {
      seen = { method: config.method, url: config.url };
      return { data: { deleted: true }, status: 200, statusText: 'OK', headers: {}, config };
    };

    await plannerService.removeTask(42);
    expect(seen).toEqual({ method: 'delete', url: '/api/planner/tasks/42' });
  });

  it('does not emit a session-expired event for a failed login (no token)', async () => {
    const handler = vi.fn();
    window.addEventListener(UNAUTHORIZED_EVENT, handler);

    api.defaults.adapter = async (config) => {
      const error = new Error('Request failed') as Error & {
        isAxiosError: boolean;
        response: unknown;
        config: unknown;
      };
      error.isAxiosError = true;
      error.response = {
        status: 401,
        statusText: 'Unauthorized',
        data: { detail: 'Invalid email or password' },
        headers: {},
        config,
      };
      error.config = config;
      throw error;
    };

    await expect(api.post('/api/auth/login', { email: 'a@b.c', password: 'wrong' })).rejects.toBeTruthy();
    expect(handler).not.toHaveBeenCalled();
    window.removeEventListener(UNAUTHORIZED_EVENT, handler);
  });
});
