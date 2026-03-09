/**
 * TypeScript interfaces mirroring the Python Pydantic schemas in
 * backend/api/schemas/project.py — field-for-field, name-for-name.
 *
 * Rules (same as backend):
 *   - All monetary values in full dollars (8_000_000, not 8_000)
 *   - All rates as decimals (0.08 = 8%, never the integer 8)
 *   - All dates as ISO strings "YYYY-MM-DD" (Python date → JSON string)
 *
 * Ground-truth field names verified against:
 *   python -c "from api.schemas.project import ProjectConfig; print(ProjectConfig().model_dump_json())"
 */

// ── Enums (exact Literal values from Python) ──────────────────────────────

export type UnitTypeEnum =
  | 'studio' | '1br' | '2br' | '3br' | 'penthouse' | 'custom';

export type AssetType = 'condo' | 'btr' | 'mixed_use' | 'townhome';

export type DrawCurveType =
  | 's_curve' | 'linear' | 'front_loaded' | 'back_loaded' | 'manual';

export type RateType = 'fixed' | 'floating';

export type InterestReserveType = 'prefunded' | 'capitalized';

export type LandLoanRepaidAt =
  | 'first_construction_draw' | 'construction_start' | 'manual_date';

export type MezzStructure = 'mezz_debt' | 'preferred_equity';

export type MezzPaymentType = 'cash_pay' | 'pik' | 'hybrid';

export type PrefCompounding = 'annual' | 'monthly';

export type DisplayUnits = 'thousands' | 'millions';

export type UserRole = 'developer' | 'lender' | 'mezz' | 'lp' | 'underwriter';

export type SensitivityVariable =
  | 'price_per_sf'
  | 'rent_per_mo'              // NOTE: 'rent_per_mo' not 'rent_per_month'
  | 'construction_cost_per_sf'
  | 'soft_cost_pct'
  | 'exit_cap_rate'
  | 'construction_loan_rate'
  | 'construction_loan_ltc'
  | 'land_cost'
  | 'developer_fee_pct'
  | 'sales_commission_pct';

export type SensitivityMetric =
  | 'levered_irr'
  | 'unlevered_irr'
  | 'equity_multiple'
  | 'net_profit'
  | 'profit_margin';

// ── UnitMix ───────────────────────────────────────────────────────────────
// Python: class UnitMix(BaseModel)

export interface UnitMix {
  // Core
  type:               UnitTypeEnum;    // Python field name is 'type', not 'unit_type'
  custom_name:        string | null;   // Required when type='custom'
  count:              number;          // integer ≥ 1
  avg_sf:             number;          // net sellable/rentable SF per unit

  // Condo / Townhome
  base_price_per_sf:  number;          // $/SF
  price_appreciation: number;          // decimal, annual; e.g. 0.03

  // BTR
  base_rent_per_mo:   number;          // $/month
  rent_appreciation:  number;          // decimal, annual
  vacancy_rate:       number;          // decimal; e.g. 0.05

  // Mixed-use retail/office
  retail_sf:          number;
  retail_nnn_rent:    number;          // $/SF/yr NNN
  retail_cap_rate:    number;          // decimal; e.g. 0.065
}

// ── DepositStructure ──────────────────────────────────────────────────────
// Python: class DepositStructure(BaseModel)

export interface DepositStructure {
  deposit_num:      number;   // 1-indexed, integer 1–5
  pct_of_price:     number;   // decimal; e.g. 0.05 = 5%   (NOT 'pct')
  months_after_sale: number;  // integer 0–36
}

// ── PhaseTiming ───────────────────────────────────────────────────────────
// Python: class PhaseTiming(BaseModel)
// Dates are ISO strings "YYYY-MM-DD" (always first of month)

export interface PhaseTiming {
  land_close_date:          string;   // "YYYY-MM-DD"
  sales_start_date:         string;   // "YYYY-MM-DD"
  presale_pct_required:     number;   // decimal; e.g. 0.70

  construction_duration_mo: number;   // integer months  (NOT 'construction_duration')
  gap_to_closing_mo:        number;   // integer months  (NOT 'gap_to_final_closing')

  draw_curve_type:          DrawCurveType;
  draw_curve_manual:        number[] | null;  // must sum to 1.0

  // BTR-specific
  months_to_stabilization:  number;   // integer months after construction
  hold_period_years:        number;   // float years before exit
}

// ── PhaseCosts ────────────────────────────────────────────────────────────
// Python: class PhaseCosts(BaseModel)

export interface PhaseCosts {
  land_cost:                  number;  // full $
  hard_cost_per_sf:           number;  // $/SF GFA
  hard_cost_contingency_pct:  number;  // decimal  (NOT 'hard_cost_contingency')
  soft_cost_pct:              number;  // decimal, % of hard costs
  developer_fee_pct:          number;  // decimal, % of total project cost
  sales_commission_pct:       number;  // decimal, % of gross revenue
  marketing_total:            number;  // full $  (NOT 'marketing_budget')
  closing_costs_pct:          number;  // decimal, buyer-side % of gross revenue
  builder_warranty_per_unit:  number;  // full $ per unit
  impact_fees_per_unit:       number;  // full $ per unit
  transfer_tax_pct:           number;  // decimal; TX=0.0, NY=0.014
  property_tax_annual:        number;  // full $/year during construction
  insurance_annual:           number;  // full $/year during construction
  inflation_rate:             number;  // decimal, annual rate applied to hard costs
  efficiency_ratio:           number;  // net SF / GFA; default 0.85

  // BTR-specific costs
  ffe_per_unit:               number;  // furniture, fixtures & equipment per unit $
  opex_ratio:                 number;  // decimal, % of EGI
  exit_cap_rate:              number;  // decimal; e.g. 0.05
  disposition_cost_pct:       number;  // decimal; e.g. 0.015
}

// ── LandLoan ──────────────────────────────────────────────────────────────
// Python: class LandLoan(BaseModel)

export interface LandLoan {
  enabled:              boolean;
  ltv:                  number;             // decimal; e.g. 0.50
  rate:                 number;             // decimal, annual; e.g. 0.07
  term_mo:              number;             // integer months  (NOT 'term_months')
  origination_fee_pct:  number;             // decimal  (NOT 'origination_fee')
  repaid_at:            LandLoanRepaidAt;
}

// ── ConstructionLoan ──────────────────────────────────────────────────────
// Python: class ConstructionLoan(BaseModel)

export interface ConstructionLoan {
  enabled:               boolean;
  ltc:                   number;             // decimal; e.g. 0.65
  rate_type:             RateType;           // 'fixed' | 'floating'
  rate:                  number;             // decimal, annual or SOFR spread
  sofr_rate:             number;             // decimal, current SOFR if floating
  interest_reserve_type: InterestReserveType;
  origination_fee_pct:   number;             // decimal
  extension_option_mo:   number;             // integer months (0 = none)
  extension_fee_pct:     number;             // decimal
}

// ── MezzFinancing ─────────────────────────────────────────────────────────
// Python: class MezzFinancing(BaseModel)

export interface MezzFinancing {
  enabled:              boolean;
  structure:            MezzStructure;
  amount:               number;    // full $
  rate:                 number;    // decimal, annual
  payment_type:         MezzPaymentType;
  cash_pay_pct:         number;    // decimal, fraction paid in cash (hybrid only)
  origination_fee_pct:  number;    // decimal
}

// ── PermanentLoan ─────────────────────────────────────────────────────────
// Python: class PermanentLoan(BaseModel)

export interface PermanentLoan {
  enabled:              boolean;
  ltv:                  number;    // decimal
  rate:                 number;    // decimal, annual
  amort_years:          number;    // integer (0 = IO)  (NOT 'amortization_years')
  origination_fee_pct:  number;    // decimal
}

// ── PhaseFinancing ────────────────────────────────────────────────────────
// Python: class PhaseFinancing(BaseModel)

export interface PhaseFinancing {
  land_loan:        LandLoan;
  construction_loan: ConstructionLoan;
  mezz:             MezzFinancing;
  permanent_loan:   PermanentLoan;
}

// ── Phase ─────────────────────────────────────────────────────────────────
// Python: class Phase(BaseModel)

export interface Phase {
  phase_num:          number;              // integer 1–4
  phase_name:         string;              // display label, max 50 chars
  unit_mix:           UnitMix[];           // 1–6 types
  deposit_structure:  DepositStructure[];  // 1–5 tranches (condo/townhome)
  timing:             PhaseTiming;
  costs:              PhaseCosts;
  financing:          PhaseFinancing;
}

// Alias used in some frontend components
export type PhaseConfig = Phase;

// ── WaterfallTier ─────────────────────────────────────────────────────────
// Python: class WaterfallTier(BaseModel)

export interface WaterfallTier {
  irr_hurdle: number | null;   // decimal; null = no IRR hurdle (residual tier)
  em_hurdle:  number | null;   // e.g. 1.5 = 1.5x; null = no EM hurdle
  lp_split:   number;          // decimal; must sum to 1.0 with gp_split
  gp_split:   number;          // decimal; auto = 1 - lp_split
}

// ── WaterfallConfig ───────────────────────────────────────────────────────
// Python: class WaterfallConfig(BaseModel)

export interface WaterfallConfig {
  lp_equity_pct:                 number;           // decimal; e.g. 0.90
  gp_equity_pct:                 number;           // decimal; must sum to 1.0 with lp
  return_of_capital_first:       boolean;
  preferred_return_rate:         number;            // decimal  (NOT 'preferred_return')
  preferred_return_compounding:  PrefCompounding;   // (NOT 'pref_compounding')
  gp_catchup_enabled:            boolean;           // (NOT 'gp_catchup')
  gp_catchup_pct:                number;            // decimal; e.g. 0.50
  tiers:                         WaterfallTier[];   // 1–3 tiers

  // Co-investment (optional)
  coinvest_enabled:              boolean;
  coinvest_name:                 string;
  coinvest_amount:               number;            // full $
  coinvest_preferred_return:     number;            // decimal
  coinvest_split_pct:            number;            // decimal, % of LP distributions
}

// ── SensitivityConfig ─────────────────────────────────────────────────────
// Python: class SensitivityConfig(BaseModel)

export interface SensitivityConfig {
  x_variable:    SensitivityVariable;
  x_range:       number[];          // exactly 5 values
  y_variable:    SensitivityVariable;
  y_range:       number[];          // exactly 5 values
  output_metric: SensitivityMetric;
}

// ── ProjectConfig — top-level ─────────────────────────────────────────────
// Python: class ProjectConfig(BaseModel)

export interface ProjectConfig {
  project_name:     string;         // max 100 chars
  project_address:  string;
  city:             string;
  state:            string;         // 2-letter US code e.g. 'TX'
  asset_type:       AssetType;
  num_phases:       number;         // integer 1–4; must equal phases.length
  display_units:    DisplayUnits;
  user_role:        UserRole;
  model_start_date: string;         // ISO "YYYY-MM-DD"

  phases:      Phase[];
  waterfall:   WaterfallConfig;
  sensitivity: SensitivityConfig;
}

// ── Preview API response ──────────────────────────────────────────────────
// Returned by POST /api/preview

export interface PreviewMetrics {
  unlevered_irr:          number;
  levered_irr:            number;
  lp_irr:                 number;
  gp_irr:                 number;
  lp_em:                  number;
  gp_em:                  number;
  net_profit:             number;
  profit_margin:          number;
  total_units:            number;
  total_gfa:              number;
  total_costs:            number;
  total_gross_revenue:    number;
  peak_debt:              number;
  total_equity_required:  number;
  n_months:               number;
}
