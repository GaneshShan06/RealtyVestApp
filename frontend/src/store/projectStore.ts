/**
 * src/store/projectStore.ts
 *
 * Global project configuration state.
 * Supports deep dot-path updates so form fields can write directly into
 * nested config fields without spreading the entire tree by hand.
 *
 * Usage:
 *   const { config, updateConfig } = useProjectStore();
 *   updateConfig('phases.0.costs.hard_cost_per_sf', 220);
 *   updateConfig('waterfall.preferred_return_rate', 0.09);
 *   updateConfig('phases.0.unit_mix.1.count', 35);
 */

import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';
import type { ProjectConfig } from '../types/project';
import { DEFAULT_PROJECT_CONFIG } from '../types/defaults';

// ── Deep immutable path-setter ─────────────────────────────────────────────

/**
 * Returns a new object with the value at `path` replaced by `value`.
 * Path is a dot-separated string; numeric segments address array indices.
 *
 * setAtPath({ a: { b: 1 } }, 'a.b', 2)  → { a: { b: 2 } }
 * setAtPath({ a: [1,2,3] }, 'a.1', 9)   → { a: [1,9,3] }
 */
function setAtPath(obj: unknown, path: string, value: unknown): unknown {
  const keys = path.split('.');
  if (keys.length === 0) return obj;

  const [head, ...rest] = keys;
  const isArrayIndex = /^\d+$/.test(head);

  if (Array.isArray(obj) && isArrayIndex) {
    const idx = Number(head);
    const copy = [...obj];
    copy[idx] = rest.length === 0 ? value : setAtPath(copy[idx], rest.join('.'), value);
    return copy;
  }

  if (obj !== null && typeof obj === 'object' && !Array.isArray(obj)) {
    return {
      ...(obj as Record<string, unknown>),
      [head]:
        rest.length === 0
          ? value
          : setAtPath((obj as Record<string, unknown>)[head], rest.join('.'), value),
    };
  }

  // Primitive leaf — just return value
  return value;
}

// ── Store interface ────────────────────────────────────────────────────────

export interface ProjectStore {
  config:   ProjectConfig;
  isDirty:  boolean;                  // true whenever config differs from last save/reset

  /** Replace the entire config (e.g. when loading a saved project). Clears isDirty. */
  setConfig: (config: ProjectConfig) => void;

  /**
   * Deep-update a single field via dot-path.
   * Supports numeric segments for array indices.
   *
   * Examples:
   *   updateConfig('project_name', 'Riverside Tower')
   *   updateConfig('phases.0.costs.hard_cost_per_sf', 220)
   *   updateConfig('waterfall.preferred_return_rate', 0.09)
   *   updateConfig('sensitivity.x_range', [600, 675, 750, 825, 900])
   */
  updateConfig: (path: string, value: unknown) => void;

  /** Reset to Austin Condo Template defaults. Clears isDirty. */
  resetConfig: () => void;

  /** Mark config as clean (call after successful save). */
  markSaved: () => void;
}

// ── Store implementation ───────────────────────────────────────────────────

export const useProjectStore = create<ProjectStore>()(
  subscribeWithSelector((set) => ({
    config:  structuredClone(DEFAULT_PROJECT_CONFIG),
    isDirty: false,

    setConfig: (config) =>
      set({ config: structuredClone(config), isDirty: false }),

    updateConfig: (path, value) =>
      set((s) => ({
        config:  setAtPath(s.config, path, value) as ProjectConfig,
        isDirty: true,
      })),

    resetConfig: () =>
      set({ config: structuredClone(DEFAULT_PROJECT_CONFIG), isDirty: false }),

    markSaved: () => set({ isDirty: false }),
  })),
);

// ── Selector helpers (memoisation shortcuts) ───────────────────────────────

/** Select only the first phase (most common case for single-phase projects). */
export const selectPhase0 = (s: ProjectStore) => s.config.phases[0];

/** Select a specific phase by 0-based index. */
export const selectPhase = (idx: number) => (s: ProjectStore) => s.config.phases[idx];
