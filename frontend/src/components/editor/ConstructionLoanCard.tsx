import { useMemo, useState }  from 'react';
import { useProjectStore }    from '../../store/projectStore';
import { Toggle, PercentInput, NumberInput, Select } from '../ui';
import { SectionCard }        from '../ui/SectionCard';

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

function F({ label, id, tip, helper, children, span2 }: {
  label: string; id: string; tip?: string; helper?: string;
  children: React.ReactNode; span2?: boolean;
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
      {helper && <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>}
    </div>
  );
}

const RATE_TYPE_OPTIONS = [
  { value: 'fixed',    label: 'Fixed Rate' },
  { value: 'floating', label: 'Floating (SOFR + spread)' },
];

const RESERVE_OPTIONS = [
  { value: 'capitalized', label: 'Capitalized (rolled into loan)' },
  { value: 'prefunded',   label: 'Pre-funded reserve account' },
];

export function ConstructionLoanCard() {
  const { config, updateConfig } = useProjectStore();
  const loan    = config.phases[0].financing.construction_loan;
  const costs   = config.phases[0].costs;
  const unitMix = config.phases[0].unit_mix;
  const base    = 'phases.0.financing.construction_loan';

  // Estimate total costs excluding land for LTC display
  const totalCostsExclLand = useMemo(() => {
    const totalNetSF  = unitMix.reduce((s, u) => s + u.count * u.avg_sf, 0);
    const gfa         = costs.efficiency_ratio > 0 ? totalNetSF / costs.efficiency_ratio : 0;
    const hardTotal   = gfa * costs.hard_cost_per_sf * (1 + costs.hard_cost_contingency_pct);
    const softTotal   = hardTotal * costs.soft_cost_pct;
    const totalUnits  = unitMix.reduce((s, u) => s + u.count, 0);
    const perUnit     = (costs.impact_fees_per_unit + costs.builder_warranty_per_unit) * totalUnits;
    return hardTotal + softTotal + costs.marketing_total + perUnit +
           costs.property_tax_annual + costs.insurance_annual;
  }, [costs, unitMix]);

  const maxLoan   = totalCostsExclLand * loan.ltc;
  const allInRate = loan.rate_type === 'floating' ? loan.sofr_rate + loan.rate : loan.rate;

  const fmtM = (n: number) => n >= 1_000_000
    ? `$${(n / 1_000_000).toFixed(2)}M`
    : `$${Math.round(n / 1_000).toLocaleString()}K`;

  return (
    <SectionCard
      title="Construction Loan"
      description="Senior debt financing for construction costs. Interest capitalized monthly."
      action={
        <Toggle
          checked={loan.enabled}
          onChange={(v) => updateConfig(`${base}.enabled`, v)}
          label={loan.enabled ? 'Enabled' : 'Disabled'}
        />
      }
    >
      {loan.enabled && (
        <div className="space-y-4">
          {/* Calculated amount banner */}
          <div className="rounded-lg px-3 py-2 text-xs" style={{ backgroundColor: '#EFF6FF', color: '#1D4ED8' }}>
            Max construction loan:{' '}
            <span className="font-mono font-semibold">{fmtM(maxLoan)}</span>
            {' '}({(loan.ltc * 100).toFixed(0)}% LTC × {fmtM(totalCostsExclLand)} total costs excl. land)
            {' · '}All-in rate:{' '}
            <span className="font-mono font-semibold">{(allInRate * 100).toFixed(2)}%</span>
          </div>

          <div className="grid grid-cols-2 gap-x-6 gap-y-4">
            <F label="LTC" id="cl-ltc"
              tip={`Loan-to-cost ratio for the construction loan.\n\nBased on total project costs EXCLUDING land (land is typically financed separately by the land loan).\n\nTypical: 55–70%. Lenders require sufficient equity "in the deal" before funding.`}
              helper="Typical: 55–70% • % of total costs excl. land"
            >
              <PercentInput id="cl-ltc" value={loan.ltc}
                onChange={(v) => updateConfig(`${base}.ltc`, v)} max={0.85} />
            </F>

            <F label="Rate Type" id="cl-rate-type"
              tip={`Fixed rate: set at closing, no market risk.\n\nFloating: SOFR + credit spread, resets periodically. Most construction loans are floating rate.`}
            >
              <Select id="cl-rate-type" value={loan.rate_type}
                onChange={(v) => updateConfig(`${base}.rate_type`, v)}
                options={RATE_TYPE_OPTIONS} />
            </F>

            <F
              label={loan.rate_type === 'floating' ? 'Credit Spread' : 'Interest Rate'}
              id="cl-rate"
              tip={loan.rate_type === 'floating'
                ? `The spread over SOFR charged by the lender.\n\nTypical: 250–450 bps (2.5–4.5%) over SOFR. Total rate = SOFR + spread.`
                : `All-in annual interest rate on the construction loan.\n\nTypical: 7–10% for 2024–2026. Interest accrues monthly on the outstanding drawn balance.`}
              helper={loan.rate_type === 'floating'
                ? `Typical: 2.5–4.5% over SOFR • All-in: ${(allInRate * 100).toFixed(2)}%`
                : 'Typical: 7–10% all-in • Accrues on drawn balance'}
            >
              <PercentInput id="cl-rate" value={loan.rate}
                onChange={(v) => updateConfig(`${base}.rate`, v)} max={0.20} />
            </F>

            {loan.rate_type === 'floating' && (
              <F label="Current SOFR" id="cl-sofr"
                tip={`Current Secured Overnight Financing Rate (SOFR). This is the benchmark rate your spread is added to.\n\nUpdate this when market rates change.`}
                helper="Current benchmark rate"
              >
                <PercentInput id="cl-sofr" value={loan.sofr_rate}
                  onChange={(v) => updateConfig(`${base}.sofr_rate`, v)} max={0.15} />
              </F>
            )}

            <F label="Interest Reserve" id="cl-reserve"
              tip={`How construction loan interest is handled:\n\n• Capitalized: interest accrues to the loan balance each month (most common for construction loans)\n• Pre-funded: an interest reserve account is funded upfront from the loan commitment`}
              helper="Capitalized = accrues to loan balance monthly"
            >
              <Select id="cl-reserve" value={loan.interest_reserve_type}
                onChange={(v) => updateConfig(`${base}.interest_reserve_type`, v)}
                options={RESERVE_OPTIONS} />
            </F>

            <F label="Origination Fee" id="cl-orig"
              tip={`Upfront lender fee as a % of the maximum loan commitment.\n\nTypical: 0.75–1.5%. Paid at initial funding or deducted from first draw.`}
              helper="Typical: 0.75–1.5% • % of loan commitment"
            >
              <PercentInput id="cl-orig" value={loan.origination_fee_pct}
                onChange={(v) => updateConfig(`${base}.origination_fee_pct`, v)} max={0.05} />
            </F>

            <F label="Extension Option" id="cl-ext"
              tip={`Number of additional months you can extend the construction loan beyond the original term.\n\n0 = no extension. Extensions typically require a fee and no material default.`}
              helper="0 = no extension • Months beyond original term"
            >
              <NumberInput id="cl-ext" value={loan.extension_option_mo}
                onChange={(v) => updateConfig(`${base}.extension_option_mo`, v)}
                min={0} max={12} step={1} suffix="mo" />
            </F>

            {loan.extension_option_mo > 0 && (
              <F label="Extension Fee" id="cl-ext-fee"
                tip={`Fee charged to exercise the extension option, as a % of the outstanding balance.\n\nTypical: 0.25–0.5% per extension period.`}
                helper="% of outstanding balance at extension"
              >
                <PercentInput id="cl-ext-fee" value={loan.extension_fee_pct}
                  onChange={(v) => updateConfig(`${base}.extension_fee_pct`, v)} max={0.02} />
              </F>
            )}
          </div>
        </div>
      )}
    </SectionCard>
  );
}
