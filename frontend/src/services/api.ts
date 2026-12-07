import axios from 'axios';
import { clearToken, getToken } from '@/utils/storage';

export const UNAUTHORIZED_EVENT = 'studyx:unauthorized';

/**
 * Single axios instance used by every service. The base URL comes from
 * `VITE_API_BASE_URL` so no backend URL is hard-coded across the app.
 */
export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/+$/, '');

export const api = axios.create({
  baseURL: API_BASE_URL,
  // Normal API calls fail fast; long-running AI calls override this per request.
  timeout: 30_000,
  headers: { Accept: 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      // Only treat a 401 as an expired session when we actually sent a token.
      // A failed login also returns 401 and must not emit a session event.
      const hadToken = Boolean(getToken());
      if (hadToken) {
        clearToken();
        if (typeof window !== 'undefined') {
          window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
        }
      }
    }
    return Promise.reject(error);
  },
);
