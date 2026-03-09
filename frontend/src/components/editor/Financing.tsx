/**
 * Financing — Step 5: Capital Stack
 *
 * Each loan type is a collapsible card with an enable/disable toggle.
 * When disabled: card body is visible but greyed out (opacity-60, pointer-events-none)
 *   so users can see what they'd configure before enabling.
 * When enabled: card body is fully interactive.
 *
 * Cards:
 *   1. Land Loan (enabled by default)
 *   2. Construction Loan (enabled by default)
 *   3. Mezzanine / Preferred Equity (disabled by default, starts collapsed)
 *   4. Permanent Loan (BTR only, enabled for BTR)
 */
import { useMemo, useState } from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { Toggle, PercentInput, NumberInput, DollarInput, Select } from '../ui';
import type { LandLoanRepaidAt, RateType, InterestReserveType, MezzStructure, MezzPaymentType } from '../../types/project';

// ── Collapsible loan card ─────────────────────────────────────────────────

interface LoanCardProps {
  title:          string;
  description:    string;
  enabled:        boolean;
  onToggle:       (v: boolean) => void;
  banner?:        React.ReactNode;   // blue calculated-amount bar
  defaultOpen?:   boolean;
  children:       React.ReactNode;
}

function LoanCard({ title, description, enabled, onToggle, banner, defaultOpen = true, children }: LoanCardProps) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="overflow-hidden rounded-xl border transition-all" style={{ borderColor: '#E5E7EB' }}>
      {/* ── Header (always visible) ─────────────────────────────── */}
      <div
        className="flex items-center justify-between gap-3 px-4 py-3"
        style={{ backgroundColor: enabled ? '#FFFFFF' : '#F8F9FA' }}
      >
        {/* Chevron + title */}
        <button
          type="button"
          className="flex flex-1 items-center gap-3 text-left"
          onClick={() => setOpen(!open)}
          aria-expanded={open}
        >
          <span
            className="flex-shrink-0 text-xs font-bold transition-transform"
            style={{ color: '#9CA3AF', transform: open ? 'rotate(90deg)' : 'rotate(0deg)', display: 'inline-block' }}
          >
            ▶
          </span>
          <div className="min-w-0">
            <p className="text-sm font-semibold truncate" style={{ color: enabled ? '#1A1A2E' : '#9CA3AF' }}>
              {title}
            </p>
            <p className="text-xs" style={{ color: '#9CA3AF' }}>{description}</p>
          </div>
        </button>

        {/* Enable toggle */}
        <Toggle
          checked={enabled}
          onChange={onToggle}
          label={enabled ? 'Enabled' : 'Disabled'}
        />
      </div>

      {/* ── Collapsible body ───────────────────────────────────── */}
      {open && (
        <div
          className="border-t px-4 py-4 space-y-4"
          style={{
            borderColor:    '#E5E7EB',
            opacity:        enabled ? 1 : 0.55,
            pointerEvents:  enabled ? 'auto' : 'none',
          }}
        >
          {/* Optional disabled notice */}
          {!enabled && (
            <p className="text-xs rounded-lg px-3 py-2" style={{ backgroundColor: '#F3F4F6', color: '#6B7280' }}>
              Enable this card to include it in the capital stack. Fields show default values for reference.
            </p>
          )}

          {/* Calculated banner */}
          {banner}

          {children}
        </div>
      )}
    </div>
  );
}

// ── Tooltip ──────────────────────────────────────────────────────────────

function Tip({ text }: { text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex items-center">
      <button type="button" aria-label="More info"
        className="ml-1.5 inline-flex h-4 w-4 flex-shrink-0 items-center justify-center rounded-full text-xs focus:outline-none"
        style={{ backgroundColor: '#E5E7EB', color: '#6B7280' }}
        onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}
      >?</button>
      {open && (
        <span className="absolute left-6 top-0 z-50 w-64 rounded-lg p-3 text-xs leading-relaxed shadow-xl"
          style={{ backgroundColor: '#1A1A2E', color: '#E5E7EB', whiteSpace: 'pre-line' }}>
          {text}
          <span className="absolute -left-1 top-2.5 h-2 w-2 rotate-45" style={{ backgroundColor: '#1A1A2E' }} />
        </span>
      )}
    </span>
  );
}

// ── Field ─────────────────────────────────────────────────────────────────

function F({ label, id, tip, helper, error, warning, children, span2 }: {
  label: string; id: string; tip?: string; helper?: string;
  error?: string; warning?: string; children: React.ReactNode; span2?: boolean;
}) {
  return (
    <div className={`flex flex-col gap-1 ${span2 ? 'col-span-2' : ''}`}>
      <div className="flex items-center">
        <label htmlFor={id} className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
          {label}
        </label>
        {tip && <Tip text={tip} />}
      </div>
      {children}
      {error
        ? <p className="text-xs" style={{ color: '#DC2626' }}>⚠ {error}</p>
        : warning
          ? <p className="text-xs font-medium" style={{ color: '#B45309' }}>⚠ {warning}</p>
          : helper
            ? <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>
            : null}
    </div>
  );
}

// ── Blue info banner ──────────────────────────────────────────────────────

function InfoBanner({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-lg px-3 py-2 text-xs" style={{ backgroundColor: '#EFF6FF', color: '#1D4ED8' }}>
      {children}
    </div>
  );
}

// ── Formatters ────────────────────────────────────────────────────────────

function fmtM(n: number) {
  return n >= 1_000_000 ? `$${(n / 1_000_000).toFixed(2)}M` : `$${Math.round(n / 1_000).toLocaleString()}K`;
}

// ── Loan option constants ─────────────────────────────────────────────────

const REPAID_AT_OPTIONS: { value: LandLoanRepaidAt; label: string }[] = [
  { value: 'first_construction_draw', label: 'First Construction Draw' },
  { value: 'construction_start',      label: 'Construction Start' },
  { value: 'manual_date',             label: 'Manual Date' },
];

const RATE_TYPE_OPTIONS: { value: RateType; label: string }[] = [
  { value: 'fixed',    label: 'Fixed Rate' },
  { value: 'floating', label: 'Floating (SOFR + spread)' },
];

const RESERVE_OPTIONS: { value: InterestReserveType; label: string }[] = [
  { value: 'capitalized', label: 'Capitalized (rolled into loan)' },
  { value: 'prefunded',   label: 'Pre-funded reserve account' },
];

const MEZZ_STRUCTURE_OPTIONS: { value: MezzStructure; label: string }[] = [
  { value: 'mezz_debt',        label: 'Mezzanine Debt' },
  { value: 'preferred_equity', label: 'Preferred Equity' },
];

const PAYMENT_OPTIONS: { value: MezzPaymentType; label: string }[] = [
  { value: 'cash_pay', label: 'Cash Pay' },
  { value: 'pik',      label: 'PIK (Accruing)' },
  { value: 'hybrid',   label: 'Hybrid (partial cash / PIK)' },
];

// ── Main component ────────────────────────────────────────────────────────

export function Financing() {
  const { config, updateConfig } = useProjectStore();
  const phase   = config.phases[0];
  const costs   = phase.costs;
  const unitMix = phase.unit_mix;
  const assetType = config.asset_type;
  const isBtr   = assetType === 'btr';

  const ll  = phase.financing.land_loan;
  const cl  = phase.financing.construction_loan;
  const mz  = phase.financing.mezz;
  const pl  = phase.financing.permanent_loan;

  const llBase = 'phases.0.financing.land_loan';
  const clBase = 'phases.0.financing.construction_loan';
  const mzBase = 'phases.0.financing.mezz';
  const plBase = 'phases.0.financing.permanent_loan';

  // Calculated amounts
  const landLoanAmt = costs.land_cost * ll.ltv;

  const totalCostsExclLand = useMemo(() => {
    const netSF    = unitMix.reduce((s, u) => s + u.count * u.avg_sf, 0);
    const gfa      = costs.efficiency_ratio > 0 ? netSF / costs.efficiency_ratio : 0;
    const hard     = gfa * costs.hard_cost_per_sf * (1 + costs.hard_cost_contingency_pct);
    const soft     = hard * costs.soft_cost_pct;
    const units    = unitMix.reduce((s, u) => s + u.count, 0);
    const perUnit  = (costs.impact_fees_per_unit + costs.builder_warranty_per_unit) * units;
    return hard + soft + costs.marketing_total + perUnit + costs.property_tax_annual + costs.insurance_annual;
  }, [costs, unitMix]);

  const maxConstLoan = totalCostsExclLand * cl.ltc;
  const allInRate    = cl.rate_type === 'floating' ? cl.sofr_rate + cl.rate : cl.rate;

  const ltcErr  = cl.enabled && cl.ltc <= 0 ? 'LTC must be greater than 0%' : undefined;
  const ltcWarn = cl.enabled && cl.ltc > 0.80
    ? `LTC of ${(cl.ltc * 100).toFixed(0)}% exceeds 80% — most lenders cap at 75–80%` : undefined;

  return (
    <div className="space-y-4">

      {/* Capital stack summary (static estimate) */}
      <div className="grid grid-cols-3 gap-3 rounded-xl border p-3" style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}>
        <StackItem label="Land Loan" amount={ll.enabled ? landLoanAmt : 0} enabled={ll.enabled} />
        <StackItem label="Construction Loan" amount={cl.enabled ? maxConstLoan : 0} enabled={cl.enabled} />
        <StackItem label="Mezz / Pref Eq" amount={mz.enabled ? mz.amount : 0} enabled={mz.enabled} />
      </div>

      {/* ── 1. Land Loan ──────────────────────────────────────── */}
      <LoanCard
        title="Land Loan"
        description="Bridge financing to acquire the land parcel. Repaid at construction start."
        enabled={ll.enabled}
        onToggle={(v) => updateConfig(`${llBase}.enabled`, v)}
        defaultOpen={true}
        banner={
          <InfoBanner>
            Land loan amount:{' '}
            <span className="font-mono font-semibold">{fmtM(landLoanAmt)}</span>
            {' '}({(ll.ltv * 100).toFixed(0)}% LTV × {fmtM(costs.land_cost)} land cost)
          </InfoBanner>
        }
      >
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">
          <F label="LTV" id="ll-ltv"
            tip="Loan-to-value for the land loan.\n\nTypical: 50–65% of land cost. Lenders are cautious on raw land."
            helper="Typical: 50–65% • % of land cost"
          >
            <PercentInput id="ll-ltv" value={ll.ltv}
              onChange={(v) => updateConfig(`${llBase}.ltv`, v)} max={0.75} />
          </F>

          <F label="Interest Rate" id="ll-rate"
            tip="Annual interest rate (interest-only throughout term).\n\nTypical: 6–9% (2024–2026 rates)."
            helper="Typical: 6–9% • Annual, interest-only"
          >
            <PercentInput id="ll-rate" value={ll.rate}
              onChange={(v) => updateConfig(`${llBase}.rate`, v)} min={0.001} max={0.20} />
          </F>

          <F label="Term" id="ll-term"
            tip="Maximum loan term. Covers pre-sales period + early construction until the construction loan repays it."
            helper="Typical: 12–36 months"
          >
            <NumberInput id="ll-term" value={ll.term_mo}
              onChange={(v) => updateConfig(`${llBase}.term_mo`, v)}
              min={1} max={60} step={1} suffix="mo" />
          </F>

          <F label="Origination Fee" id="ll-orig"
            tip="Upfront fee at closing as % of loan amount.\n\nTypical: 0.5–1.5%."
            helper="Typical: 0.5–1.5% • Paid at closing"
          >
            <PercentInput id="ll-orig" value={ll.origination_fee_pct}
              onChange={(v) => updateConfig(`${llBase}.origination_fee_pct`, v)} max={0.05} />
          </F>

          <F label="Repaid At" id="ll-repaid" span2
            tip="When the land loan is repaid. 'First Construction Draw' is most common — the construction lender pays off the land loan from the first draw."
          >
            <Select id="ll-repaid" value={ll.repaid_at}
              onChange={(v) => updateConfig(`${llBase}.repaid_at`, v)}
              options={REPAID_AT_OPTIONS} />
          </F>
        </div>
      </LoanCard>

      {/* ── 2. Construction Loan ──────────────────────────────── */}
      <LoanCard
        title="Construction Loan"
        description="Senior debt financing for construction draws. Interest capitalized monthly."
        enabled={cl.enabled}
        onToggle={(v) => updateConfig(`${clBase}.enabled`, v)}
        defaultOpen={true}
        banner={
          <InfoBanner>
            Max loan:{' '}
            <span className="font-mono font-semibold">{fmtM(maxConstLoan)}</span>
            {' '}({(cl.ltc * 100).toFixed(0)}% LTC × {fmtM(totalCostsExclLand)} costs excl. land)
            {' · '}All-in:{' '}
            <span className="font-mono font-semibold">{(allInRate * 100).toFixed(2)}%</span>
          </InfoBanner>
        }
      >
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">
          <F label="LTC" id="cl-ltc"
            tip="Loan-to-cost ratio based on total costs EXCLUDING land.\n\nTypical: 55–70%. Lenders require equity 'in the deal' before funding."
            helper="Typical: 55–70% • % of total costs excl. land"
            error={ltcErr}
            warning={ltcWarn}
          >
            <PercentInput id="cl-ltc" value={cl.ltc}
              onChange={(v) => updateConfig(`${clBase}.ltc`, v)} min={0.01} max={0.85} />
          </F>

          <F label="Rate Type" id="cl-rate-type"
            tip="Fixed rate: set at closing.\n\nFloating: SOFR + credit spread (most common for construction loans)."
          >
            <Select id="cl-rate-type" value={cl.rate_type}
              onChange={(v) => updateConfig(`${clBase}.rate_type`, v as RateType)}
              options={RATE_TYPE_OPTIONS} />
          </F>

          <F
            label={cl.rate_type === 'floating' ? 'Credit Spread' : 'Interest Rate'}
            id="cl-rate"
            tip={cl.rate_type === 'floating'
              ? 'Credit spread over SOFR.\n\nTypical: 250–450 bps (2.5–4.5%). All-in = SOFR + spread.'
              : 'All-in annual rate on the construction loan.\n\nTypical: 7–10% (2024–2026). Accrues on drawn balance.'}
            helper={cl.rate_type === 'floating'
              ? `Typical: 2.5–4.5% over SOFR • All-in: ${(allInRate * 100).toFixed(2)}%`
              : 'Typical: 7–10% all-in • Accrues on drawn balance'}
          >
            <PercentInput id="cl-rate" value={cl.rate}
              onChange={(v) => updateConfig(`${clBase}.rate`, v)} min={0.001} max={0.20} />
          </F>

          {cl.rate_type === 'floating' && (
            <F label="Current SOFR" id="cl-sofr"
              tip="Current Secured Overnight Financing Rate. Your spread is added to this.\n\nUpdate when market rates change."
              helper="Current benchmark rate"
            >
              <PercentInput id="cl-sofr" value={cl.sofr_rate}
                onChange={(v) => updateConfig(`${clBase}.sofr_rate`, v)} max={0.15} />
            </F>
          )}

          <F label="Interest Reserve" id="cl-reserve"
            tip="How construction loan interest is handled:\n\n• Capitalized: accrues to loan balance each month (most common)\n• Pre-funded: reserve funded upfront from loan commitment"
            helper="Capitalized = accrues to loan balance monthly"
          >
            <Select id="cl-reserve" value={cl.interest_reserve_type}
              onChange={(v) => updateConfig(`${clBase}.interest_reserve_type`, v as InterestReserveType)}
              options={RESERVE_OPTIONS} />
          </F>

          <F label="Origination Fee" id="cl-orig"
            tip="Upfront lender fee as % of max commitment.\n\nTypical: 0.75–1.5%."
            helper="Typical: 0.75–1.5% • % of loan commitment"
          >
            <PercentInput id="cl-orig" value={cl.origination_fee_pct}
              onChange={(v) => updateConfig(`${clBase}.origination_fee_pct`, v)} max={0.05} />
          </F>

          <F label="Extension Option" id="cl-ext"
            tip="Additional months beyond original term.\n\n0 = no extension. Requires a fee and no material default."
            helper="0 = no extension • Months beyond original term"
          >
            <NumberInput id="cl-ext" value={cl.extension_option_mo}
              onChange={(v) => updateConfig(`${clBase}.extension_option_mo`, v)}
              min={0} max={12} step={1} suffix="mo" />
          </F>

          {cl.extension_option_mo > 0 && (
            <F label="Extension Fee" id="cl-ext-fee"
              tip="Fee to exercise the extension option, % of outstanding balance.\n\nTypical: 0.25–0.5%."
              helper="% of outstanding balance at extension"
            >
              <PercentInput id="cl-ext-fee" value={cl.extension_fee_pct}
                onChange={(v) => updateConfig(`${clBase}.extension_fee_pct`, v)} max={0.02} />
            </F>
          )}
        </div>
      </LoanCard>

      {/* ── 3. Mezzanine / Preferred Equity ──────────────────── */}
      <LoanCard
        title="Mezzanine / Preferred Equity"
        description="Optional subordinate capital between senior debt and sponsor equity."
        enabled={mz.enabled}
        onToggle={(v) => updateConfig(`${mzBase}.enabled`, v)}
        defaultOpen={false}   /* starts collapsed since disabled by default */
        banner={
          <InfoBanner>
            {mz.structure === 'preferred_equity' ? 'Preferred equity' : 'Mezz loan'}:{' '}
            <span className="font-mono font-semibold">{fmtM(mz.amount)}</span>
            {' @ '}<span className="font-mono font-semibold">{(mz.rate * 100).toFixed(1)}%</span> annual
            {' '}({mz.payment_type === 'pik' ? 'PIK — accruing' : mz.payment_type === 'cash_pay' ? 'cash pay' : 'hybrid'})
          </InfoBanner>
        }
      >
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">
          <F label="Structure" id="mz-struct"
            tip="Mezzanine Debt: fixed-rate loan secured by equity pledge (2nd position). Repaid at exit.\n\nPreferred Equity: equity-like with preferred return; may participate in upside."
          >
            <Select id="mz-struct" value={mz.structure}
              onChange={(v) => updateConfig(`${mzBase}.structure`, v as MezzStructure)}
              options={MEZZ_STRUCTURE_OPTIONS} />
          </F>

          <F label="Amount" id="mz-amount"
            tip="Total mezz/preferred equity commitment. Fills gap between senior debt and sponsor equity."
            helper="Total commitment — fills gap in capital stack"
          >
            <DollarInput id="mz-amount" value={mz.amount}
              onChange={(v) => updateConfig(`${mzBase}.amount`, v)} min={10_000} />
          </F>

          <F label="Rate (Annual)" id="mz-rate"
            tip="Annual coupon or preferred return rate.\n\nTypical: 10–14% mezz debt; 8–12% pref equity."
            helper="Typical: 10–15% mezz; 8–12% pref equity"
          >
            <PercentInput id="mz-rate" value={mz.rate}
              onChange={(v) => updateConfig(`${mzBase}.rate`, v)} min={0.001} max={0.30} />
          </F>

          <F label="Payment Type" id="mz-pay"
            tip="• Cash Pay: paid monthly in cash\n• PIK: accrues and compounds — no cash payments until exit\n• Hybrid: portion paid in cash, rest accrues"
            helper="PIK = accrues to balance, no monthly payments"
          >
            <Select id="mz-pay" value={mz.payment_type}
              onChange={(v) => updateConfig(`${mzBase}.payment_type`, v as MezzPaymentType)}
              options={PAYMENT_OPTIONS} />
          </F>

          {mz.payment_type === 'hybrid' && (
            <F label="Cash-Pay Fraction" id="mz-cash-pct"
              tip="% of periodic interest paid in cash (vs. PIK'd to balance)."
              helper="% of periodic interest paid in cash"
            >
              <PercentInput id="mz-cash-pct" value={mz.cash_pay_pct}
                onChange={(v) => updateConfig(`${mzBase}.cash_pay_pct`, v)} />
            </F>
          )}

          <F label="Origination Fee" id="mz-orig"
            tip="Upfront fee at funding as % of commitment.\n\nTypical: 1–2%."
            helper="Typical: 1–2% • Paid at funding"
          >
            <PercentInput id="mz-orig" value={mz.origination_fee_pct}
              onChange={(v) => updateConfig(`${mzBase}.origination_fee_pct`, v)} max={0.05} />
          </F>
        </div>
      </LoanCard>

      {/* ── 4. Permanent Loan (BTR only) ──────────────────────── */}
      {isBtr && (
        <LoanCard
          title="Permanent Loan"
          description="Take-out financing at stabilization. Replaces the construction loan."
          enabled={pl.enabled}
          onToggle={(v) => updateConfig(`${plBase}.enabled`, v)}
          defaultOpen={true}
          banner={
            <InfoBanner>
              {(pl.ltv * 100).toFixed(0)}% LTV at stabilized value •{' '}
              <span className="font-mono font-semibold">{(pl.rate * 100).toFixed(2)}%</span> fixed rate •{' '}
              {pl.amort_years === 0 ? 'Interest-only' : `${pl.amort_years}-yr amortization`}
            </InfoBanner>
          }
        >
          <div className="grid grid-cols-2 gap-x-6 gap-y-4">
            <F label="LTV" id="pl-ltv"
              tip="Loan-to-value based on stabilized appraised value (NOI ÷ cap rate).\n\nTypical: 60–75% for agency/CMBS loans."
              helper="Typical: 60–75% • % of stabilized appraised value"
            >
              <PercentInput id="pl-ltv" value={pl.ltv}
                onChange={(v) => updateConfig(`${plBase}.ltv`, v)} max={0.80} />
            </F>

            <F label="Interest Rate" id="pl-rate"
              tip="Fixed rate on permanent loan.\n\nTypical: 5–7% for 10-year agency loans (Fannie/Freddie)."
              helper="Typical: 5–7% fixed • 10-yr term"
            >
              <PercentInput id="pl-rate" value={pl.rate}
                onChange={(v) => updateConfig(`${plBase}.rate`, v)} min={0.001} max={0.15} />
            </F>

            <F label="Amortization" id="pl-amort"
              tip="Amortization schedule in years. 0 = interest-only.\n\n25–30 years: standard for agency multifamily.\nIO: boosts cash flow but no principal paydown."
              helper="0 = interest-only • Typical: 25–30 years"
            >
              <NumberInput id="pl-amort" value={pl.amort_years}
                onChange={(v) => updateConfig(`${plBase}.amort_years`, v)}
                min={0} max={40} step={1} suffix="yrs" />
            </F>

            <F label="Origination Fee" id="pl-orig"
              tip="Upfront fee as % of loan amount.\n\nTypical: 0.25–1.0% for agency loans."
              helper="Typical: 0.25–1.0% • Lower than construction loans"
            >
              <PercentInput id="pl-orig" value={pl.origination_fee_pct}
                onChange={(v) => updateConfig(`${plBase}.origination_fee_pct`, v)} max={0.03} />
            </F>
          </div>
        </LoanCard>
      )}

      {/* Notes footer */}
      <p className="text-xs" style={{ color: '#9CA3AF' }}>
        Disabled cards are shown greyed-out with default values for reference — enable them to include in the model.
      </p>
    </div>
  );
}

// ── Capital stack summary item ────────────────────────────────────────────

function StackItem({ label, amount, enabled }: { label: string; amount: number; enabled: boolean }) {
  return (
    <div className="text-center">
      <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>{label}</p>
      <p className="mt-0.5 font-mono text-sm font-bold" style={{ color: enabled ? '#1F4981' : '#D1D5DB' }}>
        {enabled && amount > 0 ? (amount >= 1_000_000 ? `$${(amount / 1_000_000).toFixed(1)}M` : `$${Math.round(amount / 1_000)}K`) : '—'}
      </p>
      <p className="mt-0.5 text-xs" style={{ color: enabled ? '#16A34A' : '#9CA3AF' }}>
        {enabled ? 'Enabled' : 'Disabled'}
      </p>
    </div>
  );
}
