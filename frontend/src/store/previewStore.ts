/**
 * src/store/previewStore.ts
 *
 * Holds the latest result from POST /api/preview.
 * Updated by the usePreview hook (debounced on every config change).
 *
 * Usage:
 *   const { metrics, isLoading, error } = usePreviewStore();
 */

import { create } from 'zustand';
import type { PreviewMetrics } from '../types/project';

export interface PreviewStore {
  metrics:   PreviewMetrics | null;
  isLoading: boolean;
  error:     string | null;

  setMetrics:   (metrics: PreviewMetrics | null) => void;
  setLoading:   (loading: boolean) => void;
  setError:     (error: string | null) => void;
  clearMetrics: () => void;
}

export const usePreviewStore = create<PreviewStore>((set) => ({
  metrics:   null,
  isLoading: false,
  error:     null,

  setMetrics:   (metrics) => set({ metrics, error: null, isLoading: false }),
  setLoading:   (isLoading) => set({ isLoading }),
  setError:     (error) => set({ error, isLoading: false }),
  clearMetrics: () => set({ metrics: null, error: null, isLoading: false }),
}));

// ── Formatting helpers for display ─────────────────────────────────────────

/** Format a decimal IRR as a percentage string: 0.2861 → "28.6%" */
export function fmtIrr(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return `${(v * 100).toFixed(1)}%`;
}

/** Format an equity multiple: 3.24 → "3.24x" */
export function fmtEm(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return `${v.toFixed(2)}x`;
}

/** Format a dollar amount: 38_665_582 → "$38,665,582" */
export function fmtDollars(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return new Intl.NumberFormat('en-US', {
    style:    'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(v);
}

/** Format a percentage from a decimal: 0.478 → "47.8%" */
export function fmtPct(v: number | null | undefined, decimals = 1): string {
  if (v == null || !isFinite(v)) return '—';
  return `${(v * 100).toFixed(decimals)}%`;
}

/** Format a dollar amount in $000s: 38_665_582 → "$38,666K" */
export function fmtK(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return `$${Math.round(v / 1000).toLocaleString('en-US')}K`;
}
