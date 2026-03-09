/**
 * Toast / ToastContainer
 *
 * Toast     — a single notification pill with coloured left border,
 *             message, optional action button, and ✕ dismiss.
 *             Auto-dismisses after `duration` ms (if duration > 0).
 *
 * ToastContainer — fixed bottom-right overlay; renders all active toasts.
 */

import { useEffect } from 'react';
import { useToastStore } from '../../store/toastStore';
import type { Toast as ToastType } from '../../store/toastStore';

// ── Colour map per type ────────────────────────────────────────────────────

const BORDER_COLOR: Record<ToastType['type'], string> = {
  error:   '#DC2626',
  warning: '#F59E0B',
  info:    '#1F4981',
  success: '#16A34A',
};

const TEXT_COLOR: Record<ToastType['type'], string> = {
  error:   '#B91C1C',
  warning: '#92400E',
  info:    '#1F4981',
  success: '#15803D',
};

// ── Single toast item ──────────────────────────────────────────────────────

export function Toast({ id, type, message, action, duration = 0 }: ToastType) {
  const removeToast = useToastStore((s) => s.removeToast);

  useEffect(() => {
    if (duration > 0) {
      const timer = setTimeout(() => removeToast(id), duration);
      return () => clearTimeout(timer);
    }
  }, [id, duration, removeToast]);

  return (
    <div
      role="alert"
      className="flex w-80 items-start gap-3 rounded-xl bg-white p-3.5 shadow-xl"
      style={{ borderLeft: `4px solid ${BORDER_COLOR[type]}` }}
    >
      {/* Message */}
      <p
        className="flex-1 text-xs leading-relaxed"
        style={{ color: TEXT_COLOR[type] }}
      >
        {message}
      </p>

      {/* Optional action */}
      {action && (
        <button
          onClick={() => { action.onClick(); removeToast(id); }}
          className="flex-shrink-0 rounded px-2 py-1 text-xs font-semibold transition-colors"
          style={{
            backgroundColor: BORDER_COLOR[type],
            color: '#FFFFFF',
          }}
        >
          {action.label}
        </button>
      )}

      {/* Dismiss */}
      <button
        onClick={() => removeToast(id)}
        className="flex-shrink-0 text-xs font-bold leading-none"
        style={{ color: '#9CA3AF' }}
        aria-label="Dismiss"
      >
        ✕
      </button>
    </div>
  );
}

// ── Container ──────────────────────────────────────────────────────────────

export function ToastContainer() {
  const toasts = useToastStore((s) => s.toasts);

  if (toasts.length === 0) return null;

  return (
    <div
      className="fixed bottom-4 right-4 z-50 flex flex-col gap-2"
      aria-live="polite"
      aria-atomic="false"
    >
      {toasts.map((t) => (
        <Toast key={t.id} {...t} />
      ))}
    </div>
  );
}
