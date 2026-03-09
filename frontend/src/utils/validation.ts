/**
 * Per-section validation for the editor form.
 *
 * Each section returns:
 *   'valid'   — all required fields are filled in correctly
 *   'partial' — some fields filled but not complete / values look like unedited defaults
 *   'empty'   — nothing entered yet
 */
import type { ProjectConfig } from '../types/project';

export type SectionValidity = 'valid' | 'partial' | 'empty';

export function validateSection(section: number, config: ProjectConfig): SectionValidity {
  const phase = config.phases[0];

  switch (section) {
    case 1: {
      // Project name must be non-empty and changed from the stock default
      const name = config.project_name.trim();
      if (name.length === 0) return 'empty';
      if (name === 'New Condo Development') return 'partial';
      return 'valid';
    }

    case 2: {
      const mix = phase.unit_mix;
      if (mix.length === 0) return 'empty';
      const totalUnits = mix.reduce((s, u) => s + u.count, 0);
      if (totalUnits === 0) return 'empty';
      const allHaveUnits = mix.every((u) => u.count > 0);
      if (!allHaveUnits) return 'partial';
      // For condo/townhome, deposits must be configured
      const isCondo = config.asset_type === 'condo' || config.asset_type === 'townhome';
      if (isCondo) {
        const depositSum = phase.deposit_structure.reduce((s, d) => s + d.pct_of_price, 0);
        if (depositSum < 0.05) return 'partial';
      }
      return 'valid';
    }

    case 3: {
      const t = phase.timing;
      if (!t.land_close_date) return 'empty';
      if (t.construction_duration_mo < 6) return 'partial';
      const isBtr = config.asset_type === 'btr';
      if (isBtr && t.hold_period_years < 1) return 'partial';
      return 'valid';
    }

    case 4: {
      const c = phase.costs;
      if (c.land_cost === 0 && c.hard_cost_per_sf === 0) return 'empty';
      if (c.land_cost === 0 || c.hard_cost_per_sf === 0) return 'partial';
      return 'valid';
    }

    case 5: {
      // Construction loan is always on. Valid unless LTC is 0.
      const cl = phase.financing.construction_loan;
      if (!cl.enabled) return 'partial';
      if (cl.ltc === 0) return 'partial';
      return 'valid';
    }

    case 6: {
      const wf = config.waterfall;
      const splitOk = Math.abs(wf.lp_equity_pct + wf.gp_equity_pct - 1.0) < 0.001;
      if (!splitOk) return 'partial';
      if (wf.tiers.length === 0) return 'partial';
      const tiersOk = wf.tiers.every((t) => t.lp_split + t.gp_split > 0.999 && t.lp_split + t.gp_split < 1.001);
      if (!tiersOk) return 'partial';
      return 'valid';
    }

    case 7: {
      const s = config.sensitivity;
      if (s.x_range.length !== 5 || s.y_range.length !== 5) return 'partial';
      return 'valid';
    }

    case 8: {
      const preceding = [1, 2, 3, 4, 5, 6, 7].map((n) => validateSection(n, config));
      if (preceding.every((v) => v === 'valid')) return 'valid';
      if (preceding.some((v) => v === 'empty'))  return 'empty';
      return 'partial';
    }

    default:
      return 'empty';
  }
}

/** Validate all 8 sections at once. Index 0 = section 1. */
export function validateAllSections(config: ProjectConfig): SectionValidity[] {
  return [1, 2, 3, 4, 5, 6, 7, 8].map((n) => validateSection(n, config));
}
