import { useState }          from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { Toggle, PercentInput, NumberInput, Select } from '../ui';
import { SectionCard }       from '../ui/SectionCard';

// ── Inline Tooltip ────────────────────────────────────────────────────────

function Tip({ text }: { text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex items-center">
      <button
        type="button" aria-label="More info"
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

// ── Repay-at options ──────────────────────────────────────────────────────

const REPAID_AT_OPTIONS = [
  { value: 'first_construction_draw', label: 'First Construction Draw' },
  { value: 'construction_start',      label: 'Construction Start' },
  { value: 'manual_date',             label: 'Manual Date' },
] as const;

// ── Component ─────────────────────────────────────────────────────────────

export function LandLoanCard() {
  const { config, updateConfig } = useProjectStore();
  const loan     = config.phases[0].financing.land_loan;
  const landCost = config.phases[0].costs.land_cost;
  const base     = 'phases.0.financing.land_loan';

  const loanAmt = landCost * loan.ltv;
  const fmtM = (n: number) => n >= 1_000_000
    ? `$${(n / 1_000_000).toFixed(2)}M`
    : `$${Math.round(n / 1_000).toLocaleString()}K`;

  return (
    <SectionCard
      title="Land Loan"
      description="Bridge financing to acquire the land parcel. Repaid at construction start."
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
            Land loan amount:{' '}
            <span className="font-mono font-semibold">{fmtM(loanAmt)}</span>
            {' '}({(loan.ltv * 100).toFixed(0)}% LTV × {fmtM(landCost)} land cost)
          </div>

          <div className="grid grid-cols-2 gap-x-6 gap-y-4">
            <F label="LTV" id="ll-ltv"
              tip={`Loan-to-value ratio for the land loan.\n\nTypical: 50–65% of land cost.\n\nLenders are cautious on raw land — expect lower LTVs than for improved property.`}
              helper="Typical: 50–65% • % of land cost"
            >
              <PercentInput id="ll-ltv" value={loan.ltv}
                onChange={(v) => updateConfig(`${base}.ltv`, v)} max={0.75} />
            </F>

            <F label="Interest Rate" id="ll-rate"
              tip={`Annual interest rate on the land loan (interest-only).\n\nTypical: 6–9% (2024–2026 rates). Can be floating (Prime + spread) or fixed.`}
              helper="Typical: 6–9% • Annual, interest-only"
            >
              <PercentInput id="ll-rate" value={loan.rate}
                onChange={(v) => updateConfig(`${base}.rate`, v)} max={0.20} />
            </F>

            <F label="Term" id="ll-term"
              tip={`Maximum loan term in months.\n\nTypically structured to cover the pre-sales period + early construction until the construction loan is funded and repays the land loan.`}
              helper="Typical: 12–36 months"
            >
              <NumberInput id="ll-term" value={loan.term_mo}
                onChange={(v) => updateConfig(`${base}.term_mo`, v)}
                min={1} max={60} step={1} suffix="mo" />
            </F>

            <F label="Origination Fee" id="ll-orig"
              tip={`Upfront fee charged at loan closing as a % of loan amount.\n\nTypical: 0.5–1.5%. Also called "points."`}
              helper="Typical: 0.5–1.5% • Paid at closing"
            >
              <PercentInput id="ll-orig" value={loan.origination_fee_pct}
                onChange={(v) => updateConfig(`${base}.origination_fee_pct`, v)} max={0.05} />
            </F>

            <F label="Repaid At" id="ll-repaid" span2
              tip={`When the land loan is repaid.\n\n• First Construction Draw: repaid when the construction lender funds the first draw (most common)\n• Construction Start: repaid at the start of the construction period`}
            >
              <Select id="ll-repaid" value={loan.repaid_at}
                onChange={(v) => updateConfig(`${base}.repaid_at`, v)}
                options={REPAID_AT_OPTIONS as unknown as { value: string; label: string }[]} />
            </F>
          </div>
        </div>
      )}
    </SectionCard>
  );
}
