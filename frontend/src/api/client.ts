/**
 * Axios client configured to talk to the FastAPI backend.
 *
 * Base URL resolution:
 *   - Development: /api  → proxied to localhost:8000 via vite.config.ts
 *   - Production:  if VITE_API_URL is set (e.g. https://api.yourdomain.com),
 *                  uses VITE_API_URL/api; otherwise falls back to /api
 *                  (works when Vercel rewrites forward /api/* to the backend)
 *
 * Interceptors:
 *   - Request: attaches the current Supabase JWT as Authorization: Bearer
 *   - Response success: clears the 'network-error' toast when connectivity resumes.
 *   - Response error: fires a persistent 'network-error' toast on network-level failures.
 */

import axios from 'axios';
import { supabase }       from '../lib/supabase';
import { useToastStore }  from '../store/toastStore';
import { isNetworkError } from '../utils/errorUtils';

// In production set VITE_API_URL=https://your-backend.up.railway.app (no trailing slash)
const _apiRoot = import.meta.env.VITE_API_URL
  ? `${(import.meta.env.VITE_API_URL as string).replace(/\/$/, '')}/api`
  : '/api';

const client = axios.create({
  baseURL: _apiRoot,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30_000,
});

// ── Request: attach JWT ────────────────────────────────────────────────────

client.interceptors.request.use(async (config) => {
  const { data: { session } } = await supabase.auth.getSession();
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }
  return config;
});

// ── Response: network error toast ─────────────────────────────────────────

client.interceptors.response.use(
  (response) => {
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
          duration: 0,
          message:  'Connection lost — cannot reach the model server. Check your network and try again.',
        });
      }
    }
    return Promise.reject(error);
  },
);

export default client;
