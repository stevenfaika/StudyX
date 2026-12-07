import { AxiosError, AxiosHeaders, type InternalAxiosRequestConfig } from 'axios';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, UNAUTHORIZED_EVENT } from '@/services/api';
import { extractApiMessage } from '@/utils/errors';

function internalConfig(): InternalAxiosRequestConfig {
  return { headers: new AxiosHeaders() } as InternalAxiosRequestConfig;
}

function axiosErrorWithStatus(status: number, detail: string): AxiosError {
  const config = internalConfig();
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, undefined, {
    status,
    statusText: 'Error',
    data: { detail, error_code: 'TEST_ERROR' },
    headers: {},
    config,
  });
}

const originalAdapter = api.defaults.adapter;

afterEach(() => {
  api.defaults.adapter = originalAdapter;
});

describe('API error handling', () => {
  it('extracts FastAPI detail messages', () => {
    expect(extractApiMessage(axiosErrorWithStatus(403, 'Access denied.'))).toBe('Access denied.');
    expect(extractApiMessage(new Error('Boom'))).toBe('Boom');
    expect(extractApiMessage('unknown')).toBe('Something went wrong. Please try again.');
  });

  it('reads validation error arrays from the error envelope', () => {
    const config = internalConfig();
    const error = new AxiosError('Validation failed', 'ERR_BAD_REQUEST', config, undefined, {
      status: 422,
      statusText: 'Unprocessable Entity',
      data: { detail: [{ msg: 'field required' }, { msg: 'email invalid' }] },
      headers: {},
      config,
    });
    expect(extractApiMessage(error)).toBe('field required; email invalid');
  });

  it('clears the stored token and emits an event on 401 responses', async () => {
    localStorage.setItem('studyx.auth.token', 'expired-token');
    const handler = vi.fn();
    window.addEventListener(UNAUTHORIZED_EVENT, handler);

    api.defaults.adapter = async (config) => {
      throw axiosErrorWithStatus(401, 'Token expired');
    };

    await expect(api.get('/api/users/me')).rejects.toBeTruthy();

    expect(localStorage.getItem('studyx.auth.token')).toBeNull();
    expect(handler).toHaveBeenCalledTimes(1);
    window.removeEventListener(UNAUTHORIZED_EVENT, handler);
  });

  it('attaches the bearer token to outgoing requests', async () => {
    localStorage.setItem('studyx.auth.token', 'abc123');
    let authorization: unknown;
    api.defaults.adapter = async (config) => {
      authorization = config.headers?.Authorization;
      return {
        data: { ok: true },
        status: 200,
        statusText: 'OK',
        headers: {},
        config,
      };
    };

    await api.get('/api/users/me');
    expect(authorization).toBe('Bearer abc123');
  });
});
