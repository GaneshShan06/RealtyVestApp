/**
 * savedProjectsStore — localStorage-backed project list.
 *
 * Stores a list of SavedProject entries keyed by UUID.
 * Before Supabase (Task 03) this is the primary persistence mechanism.
 * Supabase wiring will replace the localStorage calls while keeping the same interface.
 *
 * Usage:
 *   const { projects, saveProject, loadProject, duplicateProject, deleteProject }
 *     = useSavedProjectsStore();
 */

import { create } from 'zustand';
import { persist }  from 'zustand/middleware';
import type { ProjectConfig } from '../types/project';

// ── Types ──────────────────────────────────────────────────────────────────

export interface SavedProject {
  id:            string;     // UUID v4 (generated client-side for now)
  name:          string;     // mirrors config.project_name
  asset_type:    string;     // mirrors config.asset_type
  city:          string;
  state:         string;
  total_units:   number;     // cached for display
  phase_count:   number;     // config.phases.length
  created_at:    string;     // ISO datetime
  last_modified: string;     // ISO datetime
  config:        ProjectConfig;
}

interface SavedProjectsStore {
  projects: SavedProject[];

  /** Upsert a project by id. Creates if id is 'new' (generates a real UUID). Returns the id. */
  saveProject: (id: string, config: ProjectConfig) => string;

  /** Return the full config for a project id (or null if not found). */
  loadProject: (id: string) => ProjectConfig | null;

  /** Deep-clone a project under a new id. Returns the new id. */
  duplicateProject: (id: string) => string | null;

  /** Remove a project by id. */
  deleteProject: (id: string) => void;
}

// ── Helpers ───────────────────────────────────────────────────────────────

function randomUUID(): string {
  // crypto.randomUUID() is available in modern browsers; fall back to a manual impl
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === 'x' ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

function projectFromConfig(id: string, config: ProjectConfig, now: string): SavedProject {
  const totalUnits = config.phases[0]?.unit_mix.reduce((s, u) => s + u.count, 0) ?? 0;
  return {
    id,
    name:          config.project_name || 'Untitled Project',
    asset_type:    config.asset_type,
    city:          config.city,
    state:         config.state,
    total_units:   totalUnits,
    phase_count:   config.phases.length,
    created_at:    now,
    last_modified: now,
    config:        structuredClone(config),
  };
}

// ── Store ──────────────────────────────────────────────────────────────────

export const useSavedProjectsStore = create<SavedProjectsStore>()(
  persist(
    (set, get) => ({
      projects: [],

      saveProject(id, config) {
        const now  = new Date().toISOString();
        const existing = get().projects.find((p) => p.id === id);

        if (id === 'new' || !existing) {
          // Create a new entry
          const newId = id === 'new' ? randomUUID() : id;
          const entry = projectFromConfig(newId, config, now);
          set((s) => ({ projects: [entry, ...s.projects] }));
          return newId;
        }

        // Update existing
        set((s) => ({
          projects: s.projects.map((p) =>
            p.id === id
              ? {
                  ...p,
                  name:          config.project_name || p.name,
                  asset_type:    config.asset_type,
                  city:          config.city,
                  state:         config.state,
                  total_units:   config.phases[0]?.unit_mix.reduce((s2, u) => s2 + u.count, 0) ?? 0,
                  phase_count:   config.phases.length,
                  last_modified: now,
                  config:        structuredClone(config),
                }
              : p,
          ),
        }));
        return id;
      },

      loadProject(id) {
        const found = get().projects.find((p) => p.id === id);
        return found ? structuredClone(found.config) : null;
      },

      duplicateProject(id) {
        const original = get().projects.find((p) => p.id === id);
        if (!original) return null;
        const now   = new Date().toISOString();
        const newId = randomUUID();
        const copy: SavedProject = {
          ...structuredClone(original),
          id:            newId,
          name:          `${original.name} (Copy)`,
          created_at:    now,
          last_modified: now,
          config: {
            ...structuredClone(original.config),
            project_name: `${original.config.project_name} (Copy)`,
          },
        };
        set((s) => ({ projects: [copy, ...s.projects] }));
        return newId;
      },

      deleteProject(id) {
        set((s) => ({ projects: s.projects.filter((p) => p.id !== id) }));
      },
    }),
    {
      name:    'devmodel-pro-projects',    // localStorage key
      version: 1,
    },
  ),
);
