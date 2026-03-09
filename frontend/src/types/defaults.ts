/**
 * DEFAULT_PROJECT_CONFIG — Austin Condo Template
 *
 * This object is the single source of truth for frontend defaults.
 * Field names and values are verified against:
 *   python -c "from api.schemas.project import ProjectConfig; print(ProjectConfig().model_dump_json())"
 *
 * Rules:
 *   - Monetary values: full dollars (8_000_000, not 8_000)
 *   - Rates: decimals (0.08 = 8%)
 *   - Dates: ISO strings "YYYY-MM-DD", always first of month
 *
 * When a user clicks "New Project", pre-populate ALL fields with this object.
 * The model generates cleanly with zero changes.
 */

import type {
  ProjectConfig,
  Phase,
  UnitMix,
  DepositStructure,
  PhaseTiming,
  PhaseCosts,
  LandLoan,
  ConstructionLoan,
  MezzFinancing,
  PermanentLoan,
  PhaseFinancing,
  WaterfallConfig,
  WaterfallTier,
  SensitivityConfig,
  UserRole,
  SensitivityVariable,
  SensitivityMetric,
} from './project';

// ── Date helpers (mirror Python's _first_of_current_month / _first_of_month_plus) ──

function firstOfCurrentMonth(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-01`;
}

function firstOfMonthPlus(baseIso: string, months: number): string {
  const [y, m] = baseIso.split('-').map(Number);
  const total = (m - 1) + months;
  const newYear = y + Math.floor(total / 12);
  const newMonth = (total % 12) + 1;
  return `${newYear}-${String(newMonth).padStart(2, '0')}-01`;
}

const MODEL_START = firstOfCurrentMonth();

// ── Unit mix — Austin Condo Template ─────────────────────────────────────
// 50 × 1BR + 30 × 2BR + 20 × 3BR = 100 units

const DEFAULT_UNIT_MIX: UnitMix[] = [
  {
    type:               '1br',
    custom_name:        null,
    count:              50,
    avg_sf:             750,
    base_price_per_sf:  750,
    price_appreciation: 0.03,
    base_rent_per_mo:   2200,
    rent_appreciation:  0.03,
    vacancy_rate:       0.05,
    retail_sf:          0,
    retail_nnn_rent:    30,
    retail_cap_rate:    0.065,
  },
  {
    type:               '2br',
    custom_name:        null,
    count:              30,
    avg_sf:             1100,
    base_price_per_sf:  720,
    price_appreciation: 0.03,
    base_rent_per_mo:   2200,
    rent_appreciation:  0.03,
    vacancy_rate:       0.05,
    retail_sf:          0,
    retail_nnn_rent:    30,
    retail_cap_rate:    0.065,
  },
  {
    type:               '3br',
    custom_name:        null,
    count:              20,
    avg_sf:             1500,
    base_price_per_sf:  700,
    price_appreciation: 0.03,
    base_rent_per_mo:   2200,
    rent_appreciation:  0.03,
    vacancy_rate:       0.05,
    retail_sf:          0,
    retail_nnn_rent:    30,
    retail_cap_rate:    0.065,
  },
];

// ── Deposit structure — 3 tranches, 15% total ─────────────────────────────

const DEFAULT_DEPOSIT_STRUCTURE: DepositStructure[] = [
  { deposit_num: 1, pct_of_price: 0.05, months_after_sale: 0  },
  { deposit_num: 2, pct_of_price: 0.05, months_after_sale: 6  },
  { deposit_num: 3, pct_of_price: 0.05, months_after_sale: 12 },
];

// ── Timing ────────────────────────────────────────────────────────────────

const DEFAULT_TIMING: PhaseTiming = {
  land_close_date:          MODEL_START,
  sales_start_date:         firstOfMonthPlus(MODEL_START, 2),
  presale_pct_required:     0.70,
  construction_duration_mo: 24,
  gap_to_closing_mo:        3,
  draw_curve_type:          's_curve',
  draw_curve_manual:        null,
  months_to_stabilization:  12,
  hold_period_years:        5.0,
};

// ── Costs ─────────────────────────────────────────────────────────────────

const DEFAULT_COSTS: PhaseCosts = {
  land_cost:                  8_000_000,
  hard_cost_per_sf:           200,
  hard_cost_contingency_pct:  0.05,
  soft_cost_pct:              0.12,
  developer_fee_pct:          0.04,
  sales_commission_pct:       0.03,
  marketing_total:            500_000,
  closing_costs_pct:          0.015,
  builder_warranty_per_unit:  2_000,
  impact_fees_per_unit:       8_000,
  transfer_tax_pct:           0.00,
  property_tax_annual:        150_000,
  insurance_annual:           80_000,
  inflation_rate:             0.03,
  efficiency_ratio:           0.85,
  // BTR-specific (present but inactive for condo)
  ffe_per_unit:               2_000,
  opex_ratio:                 0.40,
  exit_cap_rate:              0.05,
  disposition_cost_pct:       0.015,
};

// ── Financing ─────────────────────────────────────────────────────────────

const DEFAULT_LAND_LOAN: LandLoan = {
  enabled:             true,
  ltv:                 0.50,
  rate:                0.07,
  term_mo:             24,
  origination_fee_pct: 0.01,
  repaid_at:           'first_construction_draw',
};

const DEFAULT_CONSTRUCTION_LOAN: ConstructionLoan = {
  enabled:               true,
  ltc:                   0.65,
  rate_type:             'fixed',
  rate:                  0.085,
  sofr_rate:             0.053,
  interest_reserve_type: 'capitalized',
  origination_fee_pct:   0.01,
  extension_option_mo:   0,
  extension_fee_pct:     0.005,
};

const DEFAULT_MEZZ: MezzFinancing = {
  enabled:             false,
  structure:           'mezz_debt',
  amount:              3_000_000,
  rate:                0.12,
  payment_type:        'pik',
  cash_pay_pct:        0.50,
  origination_fee_pct: 0.015,
};

const DEFAULT_PERMANENT_LOAN: PermanentLoan = {
  enabled:             false,
  ltv:                 0.65,
  rate:                0.06,
  amort_years:         30,
  origination_fee_pct: 0.005,
};

const DEFAULT_FINANCING: PhaseFinancing = {
  land_loan:         DEFAULT_LAND_LOAN,
  construction_loan: DEFAULT_CONSTRUCTION_LOAN,
  mezz:              DEFAULT_MEZZ,
  permanent_loan:    DEFAULT_PERMANENT_LOAN,
};

// ── Phase I ───────────────────────────────────────────────────────────────

export const DEFAULT_PHASE: Phase = {
  phase_num:         1,
  phase_name:        'Phase I',
  unit_mix:          DEFAULT_UNIT_MIX,
  deposit_structure: DEFAULT_DEPOSIT_STRUCTURE,
  timing:            DEFAULT_TIMING,
  costs:             DEFAULT_COSTS,
  financing:         DEFAULT_FINANCING,
};

// ── Waterfall — 3-tier, 90/10 LP/GP, 8% pref ─────────────────────────────

const DEFAULT_WATERFALL_TIERS: WaterfallTier[] = [
  { irr_hurdle: 0.12, em_hurdle: 1.5,  lp_split: 0.80, gp_split: 0.20 },
  { irr_hurdle: 0.18, em_hurdle: 2.0,  lp_split: 0.70, gp_split: 0.30 },
  { irr_hurdle: null, em_hurdle: null, lp_split: 0.60, gp_split: 0.40 },
];

export const DEFAULT_WATERFALL: WaterfallConfig = {
  lp_equity_pct:                0.90,
  gp_equity_pct:                0.10,
  return_of_capital_first:      true,
  preferred_return_rate:        0.08,
  preferred_return_compounding: 'annual',
  gp_catchup_enabled:           true,
  gp_catchup_pct:               0.50,
  tiers:                        DEFAULT_WATERFALL_TIERS,
  coinvest_enabled:             false,
  coinvest_name:                'Co-Investor',
  coinvest_amount:              0,
  coinvest_preferred_return:    0.08,
  coinvest_split_pct:           0,
};

// ── Sensitivity — price/SF vs hard cost/SF → levered IRR ─────────────────

export const DEFAULT_SENSITIVITY: SensitivityConfig = {
  x_variable:    'price_per_sf',
  x_range:       [650, 700, 750, 800, 850],
  y_variable:    'construction_cost_per_sf',
  y_range:       [170, 185, 200, 215, 230],
  output_metric: 'levered_irr',
};

// ── Top-level ProjectConfig — Austin Condo Template ───────────────────────

export const DEFAULT_PROJECT_CONFIG: ProjectConfig = {
  project_name:     'New Condo Development',
  project_address:  '123 Main Street',
  city:             'Austin',
  state:            'TX',
  asset_type:       'condo',
  num_phases:       1,
  display_units:    'thousands',
  user_role:        'developer',
  model_start_date: MODEL_START,

  phases:      [DEFAULT_PHASE],
  waterfall:   DEFAULT_WATERFALL,
  sensitivity: DEFAULT_SENSITIVITY,
};

// ── State → Transfer Tax lookup ───────────────────────────────────────────
// Source: UI_DEFAULTS_VALIDATION.md

export const STATE_TRANSFER_TAX: Record<string, number> = {
  TX: 0.0000,
  AZ: 0.0000,
  FL: 0.0070,
  CA: 0.0011,
  IL: 0.0010,
  GA: 0.0010,
  CO: 0.0001,
  NC: 0.0020,
  WA: 0.0128,
  NY: 0.0140,
  NJ: 0.0100,
  PA: 0.0200,
  MA: 0.00456,
};

/** Returns the default transfer tax for a state, or 0.005 (conservative) if unknown. */
export function getTransferTaxForState(state: string): number {
  return STATE_TRANSFER_TAX[state.toUpperCase()] ?? 0.005;
}

// ── Smart sensitivity range helper ────────────────────────────────────────

/**
 * Given a base case value, generate 5 values at ±15% around the centre.
 * Matches the "smart default" spec in UI_DEFAULTS_VALIDATION.md Section 7.
 */
export function makeSensitivityRange(baseValue: number): number[] {
  if (!isFinite(baseValue) || baseValue === 0) {
    // Return a sensible ±15% range anchored at 1.0 when base is degenerate
    return [0.85, 0.925, 1.0, 1.075, 1.15];
  }
  const factors = [0.85, 0.925, 1.0, 1.075, 1.15];
  return factors.map(f => Math.round(baseValue * f * 100) / 100);
}

/** Extract the base-case value for a sensitivity variable from the project config. */
export function getBaseValueForVariable(variable: SensitivityVariable, config: ProjectConfig): number {
  const costs  = config.phases[0].costs;
  const cl     = config.phases[0].financing.construction_loan;
  const unitMix = config.phases[0].unit_mix;
  const avgPriceSf = unitMix.reduce((s, u) => s + u.base_price_per_sf * u.count, 0)
                  / Math.max(1, unitMix.reduce((s, u) => s + u.count, 0));
  const avgRent   = unitMix.reduce((s, u) => s + u.base_rent_per_mo * u.count, 0)
                  / Math.max(1, unitMix.reduce((s, u) => s + u.count, 0));

  switch (variable) {
    case 'price_per_sf':             return avgPriceSf;
    case 'rent_per_mo':              return avgRent;
    case 'construction_cost_per_sf': return costs.hard_cost_per_sf;
    case 'soft_cost_pct':            return costs.soft_cost_pct;
    case 'exit_cap_rate':            return costs.exit_cap_rate;
    case 'construction_loan_rate':   return cl.rate;
    case 'construction_loan_ltc':    return cl.ltc;
    case 'land_cost':                return costs.land_cost;
    case 'developer_fee_pct':        return costs.developer_fee_pct;
    case 'sales_commission_pct':     return costs.sales_commission_pct;
    default:                         return 1;
  }
}

// ── US States ─────────────────────────────────────────────────────────────

export const US_STATES = [
  'AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA',
  'HI','ID','IL','IN','IA','KS','KY','LA','ME','MD',
  'MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ',
  'NM','NY','NC','ND','OH','OK','OR','PA','RI','SC',
  'SD','TN','TX','UT','VT','VA','WA','WV','WI','WY', 'DC',
] as const;

export type USState = typeof US_STATES[number];

// ── Role descriptions ─────────────────────────────────────────────────────

export const ROLE_INFO: Record<UserRole, { label: string; description: string; tabs: string }> = {
  developer: {
    label:       'Developer / Sponsor',
    description: 'Full project detail — all tabs, GP promote, phase breakdown, sensitivity',
    tabs:        'Cover · Dashboard · Config · Phase(s) · Consolidated · Waterfall · Sensitivity · Checks',
  },
  lender: {
    label:       'Construction Lender',
    description: 'Loan sizing, draw schedule, coverage ratios, stress test',
    tabs:        'Cover · Config · Consolidated · Sensitivity',
  },
  mezz: {
    label:       'Mezzanine / Debt Fund',
    description: 'Capital stack, mezz coverage, waterfall position',
    tabs:        'Cover · Config · Consolidated · Waterfall · Sensitivity',
  },
  lp: {
    label:       'LP Investor',
    description: 'LP IRR, equity multiple, J-curve, waterfall mechanics',
    tabs:        'Cover · Waterfall · Sensitivity',
  },
  underwriter: {
    label:       'Insurance Underwriter',
    description: 'Insurable value, peak debt, construction timeline',
    tabs:        'Cover · Config',
  },
};

// ── Sensitivity variable/metric labels ───────────────────────────────────

export const SENSITIVITY_VARIABLE_LABELS: Record<SensitivityVariable, string> = {
  price_per_sf:             'Price per SF',
  rent_per_mo:              'Rent per Month',
  construction_cost_per_sf: 'Construction Cost per SF',
  soft_cost_pct:            'Soft Cost %',
  exit_cap_rate:            'Exit Cap Rate',
  construction_loan_rate:   'Construction Loan Rate',
  construction_loan_ltc:    'Construction Loan LTC %',
  land_cost:                'Land Cost ($)',
  developer_fee_pct:        'Developer Fee %',
  sales_commission_pct:     'Sales Commission %',
};

export const SENSITIVITY_METRIC_LABELS: Record<SensitivityMetric, string> = {
  levered_irr:    'Levered IRR',
  unlevered_irr:  'Unlevered IRR',
  equity_multiple:'Equity Multiple',
  net_profit:     'Net Profit ($)',
  profit_margin:  'Profit Margin (%)',
};
