/**
 * Axios client configured to talk to the FastAPI backend.
 * Base URL: /api (proxied to localhost:8000 in dev via vite.config.ts)
 *
 * Interceptors:
 *   - Success: clears the 'network-error' toast when connectivity resumes.
 *   - Error: fires a persistent 'network-error' toast on network-level failures
 *            (no response received = server down / unreachable).
 *            HTTP errors (4xx/5xx) are NOT intercepted — they bubble to the caller.
 */

import axios from 'axios';
import { useToastStore } from '../store/toastStore';
import { isNetworkError } from '../utils/errorUtils';

const client = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 30_000,
});

// ── Interceptors ───────────────────────────────────────────────────────────

client.interceptors.response.use(
  (response) => {
    // Clear the network-error toast on any successful response
    const { toasts, removeToast } = useToastStore.getState();
    if (toasts.some((t) => t.id === 'network-error')) {
      removeToast('network-error');
    }
    return response;
  },
  (error) => {
    if (isNetworkError(error)) {
      const { toasts, addToast } = useToastStore.getState();
      if (!toasts.some((t) => t.id === 'network-error')) {
        addToast({
          id:       'network-error',
          type:     'error',
          duration: 0,   // persistent — dismissed when backend responds again
          message:  'Connection lost — backend is unreachable on port 8000.',
        });
      }
    }
    return Promise.reject(error);
  },
);

export default client;
