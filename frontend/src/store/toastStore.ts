/**
 * src/store/toastStore.ts
 *
 * Global toast notification state.
 *
 * Usage (outside React):
 *   useToastStore.getState().addToast({ id: 'x', type: 'error', message: 'Oops' });
 *
 * Usage (inside React):
 *   const { addToast } = useToastStore();
 */

import { create } from 'zustand';

// ── Types ──────────────────────────────────────────────────────────────────

export interface Toast {
  id:       string;
  type:     'error' | 'warning' | 'info' | 'success';
  message:  string;
  /** Optional action button shown inside the toast. */
  action?:  { label: string; onClick: () => void };
  /**
   * Auto-dismiss delay in ms.
   * 0 (or omitted) = persistent until manually dismissed.
   */
  duration?: number;
}

export interface ToastStore {
  toasts:       Toast[];
  addToast:     (toast: Toast) => void;
  removeToast:  (id: string) => void;
  clearAll:     () => void;
}

// ── Store ──────────────────────────────────────────────────────────────────

export const useToastStore = create<ToastStore>((set) => ({
  toasts: [],

  addToast: (toast) =>
    set((s) => ({
      toasts: s.toasts.some((t) => t.id === toast.id)
        ? s.toasts                   // deduplicate by id
        : [...s.toasts, toast],
    })),

  removeToast: (id) =>
    set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),

  clearAll: () => set({ toasts: [] }),
}));
