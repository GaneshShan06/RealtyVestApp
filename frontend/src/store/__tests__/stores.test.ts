/**
 * Store unit tests — run with: npx vitest run src/store/__tests__/stores.test.ts
 *
 * Tests the deep-path updateConfig utility exhaustively since it is the
 * most critical piece of custom logic in the store layer.
 */

import { describe, it, expect, beforeEach } from 'vitest';
import { useProjectStore } from '../projectStore';
import { usePreviewStore, fmtIrr, fmtEm, fmtDollars, fmtPct, fmtK } from '../previewStore';
import { useAuthStore, PLAN_LIMITS } from '../authStore';
import { DEFAULT_PROJECT_CONFIG } from '../../types/defaults';

// ── Helpers ────────────────────────────────────────────────────────────────

/** Get a fresh store state without React rendering overhead. */
function getProject() { return useProjectStore.getState(); }
function getPreview()  { return usePreviewStore.getState(); }
function getAuth()     { return useAuthStore.getState(); }

// ── projectStore ───────────────────────────────────────────────────────────

describe('projectStore — updateConfig deep-path setter', () => {
  beforeEach(() => {
    useProjectStore.getState().resetConfig();
  });

  it('updates a top-level scalar', () => {
    getProject().updateConfig('project_name', 'Riverside Tower');
    expect(getProject().config.project_name).toBe('Riverside Tower');
  });

  it('updates a nested scalar two levels deep', () => {
    getProject().updateConfig('waterfall.preferred_return_rate', 0.09);
    expect(getProject().config.waterfall.preferred_return_rate).toBe(0.09);
  });

  it('updates a deeply nested scalar four levels deep', () => {
    getProject().updateConfig('phases.0.costs.hard_cost_per_sf', 220);
    expect(getProject().config.phases[0].costs.hard_cost_per_sf).toBe(220);
  });

  it('updates a 5-level nested field (financing)', () => {
    getProject().updateConfig('phases.0.financing.construction_loan.ltc', 0.70);
    expect(getProject().config.phases[0].financing.construction_loan.ltc).toBe(0.70);
  });

  it('updates an array element within a nested array', () => {
    getProject().updateConfig('phases.0.unit_mix.1.count', 35);
    expect(getProject().config.phases[0].unit_mix[1].count).toBe(35);
  });

  it('replaces an entire array value', () => {
    getProject().updateConfig('sensitivity.x_range', [600, 675, 750, 825, 900]);
    expect(getProject().config.sensitivity.x_range).toEqual([600, 675, 750, 825, 900]);
  });

  it('does not mutate sibling fields when updating a nested value', () => {
    const beforeLand = getProject().config.phases[0].costs.land_cost;
    getProject().updateConfig('phases.0.costs.hard_cost_per_sf', 250);
    expect(getProject().config.phases[0].costs.land_cost).toBe(beforeLand);
  });

  it('does not mutate sibling phases when updating phase 0', () => {
    // Temporarily add a second phase entry to test isolation
    const twoPhaseConfig = {
      ...DEFAULT_PROJECT_CONFIG,
      num_phases: 2,
      phases: [
        DEFAULT_PROJECT_CONFIG.phases[0],
        { ...DEFAULT_PROJECT_CONFIG.phases[0], phase_num: 2, phase_name: 'Phase II' },
      ],
    };
    getProject().setConfig(twoPhaseConfig);
    getProject().updateConfig('phases.0.costs.land_cost', 5_000_000);
    expect(getProject().config.phases[1].costs.land_cost).toBe(DEFAULT_PROJECT_CONFIG.phases[0].costs.land_cost);
  });

  it('sets isDirty=true on updateConfig and false on reset', () => {
    expect(getProject().isDirty).toBe(false);
    getProject().updateConfig('project_name', 'Dirty');
    expect(getProject().isDirty).toBe(true);
    getProject().resetConfig();
    expect(getProject().isDirty).toBe(false);
  });

  it('setConfig clears isDirty', () => {
    getProject().updateConfig('project_name', 'Dirty');
    expect(getProject().isDirty).toBe(true);
    getProject().setConfig(DEFAULT_PROJECT_CONFIG);
    expect(getProject().isDirty).toBe(false);
  });

  it('markSaved clears isDirty without resetting config', () => {
    getProject().updateConfig('project_name', 'Saved Name');
    getProject().markSaved();
    expect(getProject().isDirty).toBe(false);
    expect(getProject().config.project_name).toBe('Saved Name');
  });

  it('resetConfig restores all Austin Condo Template values', () => {
    getProject().updateConfig('project_name', 'Something Else');
    getProject().updateConfig('phases.0.costs.hard_cost_per_sf', 999);
    getProject().resetConfig();
    const { config } = getProject();
    expect(config.project_name).toBe('New Condo Development');
    expect(config.phases[0].costs.hard_cost_per_sf).toBe(200);
    expect(config.phases[0].financing.land_loan.ltv).toBe(0.50);
    expect(config.waterfall.preferred_return_rate).toBe(0.08);
  });
});

// ── previewStore ───────────────────────────────────────────────────────────

describe('previewStore', () => {
  beforeEach(() => getPreview().clearMetrics());

  it('starts with null metrics and not loading', () => {
    expect(getPreview().metrics).toBeNull();
    expect(getPreview().isLoading).toBe(false);
    expect(getPreview().error).toBeNull();
  });

  it('setMetrics stores metrics and clears error', () => {
    getPreview().setError('previous error');
    const m = { unlevered_irr: 0.2861 } as never;
    getPreview().setMetrics(m);
    expect(getPreview().metrics).toEqual(m);
    expect(getPreview().error).toBeNull();
  });

  it('setError stores error and clears loading', () => {
    getPreview().setLoading(true);
    getPreview().setError('IRR did not converge');
    expect(getPreview().error).toBe('IRR did not converge');
    expect(getPreview().isLoading).toBe(false);
  });
});

// ── previewStore formatting helpers ───────────────────────────────────────

describe('previewStore — formatting helpers', () => {
  it('fmtIrr', () => {
    expect(fmtIrr(0.2861)).toBe('28.6%');
    expect(fmtIrr(0.0)).toBe('0.0%');
    expect(fmtIrr(null)).toBe('—');
    expect(fmtIrr(undefined)).toBe('—');
  });

  it('fmtEm', () => {
    expect(fmtEm(3.24)).toBe('3.24x');
    expect(fmtEm(1.0)).toBe('1.00x');
    expect(fmtEm(null)).toBe('—');
  });

  it('fmtDollars', () => {
    expect(fmtDollars(38_665_582)).toBe('$38,665,582');
    expect(fmtDollars(0)).toBe('$0');
    expect(fmtDollars(null)).toBe('—');
  });

  it('fmtPct', () => {
    expect(fmtPct(0.478)).toBe('47.8%');
    expect(fmtPct(0.2861, 2)).toBe('28.61%');
    expect(fmtPct(null)).toBe('—');
  });

  it('fmtK', () => {
    expect(fmtK(38_665_582)).toBe('$38,666K');
    expect(fmtK(null)).toBe('—');
  });
});

// ── authStore ──────────────────────────────────────────────────────────────

describe('authStore', () => {
  beforeEach(() => useAuthStore.getState().signOut());

  it('starts unauthenticated', () => {
    const { isAuthenticated, user, plan } = getAuth();
    expect(isAuthenticated).toBe(false);
    expect(user).toBeNull();
    expect(plan).toBe('free');
  });

  it('setUser authenticates', () => {
    getAuth().setUser({
      id: 'u1', email: 'dev@example.com',
      display_name: 'Dev User', avatar_url: null,
      created_at: '2025-01-01',
    });
    expect(getAuth().isAuthenticated).toBe(true);
    expect(getAuth().user?.email).toBe('dev@example.com');
    expect(getAuth().isLoadingAuth).toBe(false);
  });

  it('setUser(null) de-authenticates', () => {
    getAuth().setUser({ id: 'u1', email: 'x@x.com', display_name: 'X', avatar_url: null, created_at: '2025-01-01' });
    getAuth().setUser(null);
    expect(getAuth().isAuthenticated).toBe(false);
    expect(getAuth().user).toBeNull();
  });

  it('signOut resets to free plan', () => {
    getAuth().setPlan('pro');
    getAuth().signOut();
    expect(getAuth().plan).toBe('free');
  });
});

// ── PLAN_LIMITS ────────────────────────────────────────────────────────────

describe('PLAN_LIMITS feature gates', () => {
  it('free plan cannot export or save projects', () => {
    expect(PLAN_LIMITS.free.canExport).toBe(false);
    expect(PLAN_LIMITS.free.canSaveProjects).toBe(false);
    expect(PLAN_LIMITS.free.maxPhases).toBe(1);
  });

  it('pro plan can export and save projects', () => {
    expect(PLAN_LIMITS.pro.canExport).toBe(true);
    expect(PLAN_LIMITS.pro.canSaveProjects).toBe(true);
    expect(PLAN_LIMITS.pro.maxPhases).toBe(4);
  });
});
