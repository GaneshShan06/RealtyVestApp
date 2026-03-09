/**
 * Shared error utilities for API call error handling.
 * Handles Axios error shapes correctly — extracts server-provided
 * detail messages before falling back to generic friendly text.
 */

import type { AxiosError } from 'axios';

/** True when the request was sent but no response was received (server down / network issue). */
export function isNetworkError(err: unknown): boolean {
  const axiosErr = err as AxiosError;
  return !!(axiosErr?.request) && !(axiosErr?.response);
}

/** Convert any thrown error into a user-friendly, non-technical string. */
export function toFriendlyError(err: unknown): string {
  const axiosErr = err as AxiosError<{ detail?: string; error?: string }>;

  // Prefer server-supplied detail over generic messages
  if (axiosErr?.response?.data?.detail) return axiosErr.response.data.detail;
  if (axiosErr?.response?.data?.error)  return axiosErr.response.data.error;

  if (isNetworkError(err))
    return 'Cannot reach the model server. Make sure the backend is running on port 8000.';

  if (
    axiosErr?.code === 'ECONNABORTED' ||
    (err instanceof Error && err.message.toLowerCase().includes('timeout'))
  )
    return 'The server took too long to respond. Try again in a moment.';

  if (err instanceof Error) return err.message;

  return 'An unexpected error occurred. Please try again.';
}
