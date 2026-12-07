import axios from 'axios';

/**
 * Turn any thrown value into a human-readable message. FastAPI returns
 * `{ detail, error_code }` — `detail` may also be a list of validation errors.
 */
export function extractApiMessage(
  error: unknown,
  fallback = 'Something went wrong. Please try again.',
): string {
  if (axios.isAxiosError(error)) {
    if (error.code === 'ERR_NETWORK') {
      return 'Cannot reach the StudyX backend. Make sure it is running and VITE_API_BASE_URL is correct.';
    }
    if (error.code === 'ECONNABORTED') {
      return 'The request timed out. Please try again.';
    }
    const status = error.response?.status;
    const data = error.response?.data as
      | { detail?: string | { msg?: string }[]; error_code?: string }
      | string
      | undefined;

    if (typeof data === 'string' && data.trim()) return data.trim();
    if (data && typeof data === 'object' && data.detail) {
      if (typeof data.detail === 'string') return data.detail;
      if (Array.isArray(data.detail)) {
        const parts = data.detail
          .map((item) => (item && typeof item.msg === 'string' ? item.msg : ''))
          .filter(Boolean);
        if (parts.length) return parts.join('; ');
      }
    }
    if (status === 401) return 'Your session has expired. Please sign in again.';
    if (status === 403) return 'You do not have permission to perform this action.';
    if (status === 404) return 'The requested resource was not found.';
    if (status === 422) return 'Some of the submitted values are invalid.';
    if (status && status >= 500) return 'The server ran into a problem. Please try again later.';
    if (error.message) return error.message;
  }
  if (error instanceof Error && error.message) return error.message;
  return fallback;
}
