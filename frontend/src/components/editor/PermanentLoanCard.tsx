import { useState }          from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { Toggle, PercentInput, NumberInput } from '../ui';
import { SectionCard }       from '../ui/SectionCard';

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

function F({ label, id, tip, helper, children }: {
  label: string; id: string; tip?: string; helper?: string; children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1">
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

export function PermanentLoanCard() {
  const { config, updateConfig } = useProjectStore();
  const loan = config.phases[0].financing.permanent_loan;
  const base  = 'phases.0.financing.permanent_loan';

  const monthlyPaymentNote = loan.amort_years === 0 ? 'Interest-only' : `${loan.amort_years}-yr amortization`;

  return (
    <SectionCard
      title="Permanent Loan"
      description="Take-out / permanent financing at stabilization. Replaces the construction loan for BTR projects."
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
          {/* Summary banner */}
          <div className="rounded-lg px-3 py-2 text-xs" style={{ backgroundColor: '#EFF6FF', color: '#1D4ED8' }}>
            {(loan.ltv * 100).toFixed(0)}% LTV at stabilized value •{' '}
            <span className="font-mono font-semibold">{(loan.rate * 100).toFixed(2)}%</span> fixed rate •{' '}
            {monthlyPaymentNote}
          </div>

          <div className="grid grid-cols-2 gap-x-6 gap-y-4">
            <F label="LTV" id="pl-ltv"
              tip={`Loan-to-value ratio based on the stabilized appraised value (determined by NOI ÷ exit cap rate).\n\nTypical: 60–75% for agency/CMBS permanent loans.\n\nHigher LTV = more proceeds but lower DSCR.`}
              helper="Typical: 60–75% • % of stabilized appraised value"
            >
              <PercentInput id="pl-ltv" value={loan.ltv}
                onChange={(v) => updateConfig(`${base}.ltv`, v)} max={0.80} />
            </F>

            <F label="Interest Rate" id="pl-rate"
              tip={`Fixed interest rate on the permanent loan.\n\nTypical: 5–7% for 10-year agency loans (Fannie Mae, Freddie Mac) in 2024–2026.\n\nFor BTR development loans, add 25–50 bps to market rates.`}
              helper="Typical: 5–7% fixed • 10-yr term"
            >
              <PercentInput id="pl-rate" value={loan.rate}
                onChange={(v) => updateConfig(`${base}.rate`, v)} max={0.15} />
            </F>

            <F label="Amortization" id="pl-amort"
              tip={`Amortization schedule in years. 0 = interest-only.\n\n• 25–30 years: standard for agency multifamily\n• Interest-only: common for value-add or bridge loans; boosts cash flow but no principal paydown\n\nSets monthly debt service payments.`}
              helper="0 = interest-only • Typical: 25–30 years"
            >
              <NumberInput id="pl-amort" value={loan.amort_years}
                onChange={(v) => updateConfig(`${base}.amort_years`, v)}
                min={0} max={40} step={1} suffix="yrs" />
            </F>

            <F label="Origination Fee" id="pl-orig"
              tip={`Upfront lender fee as a % of the loan amount.\n\nTypical: 0.25–1.0% for agency loans. Lower than construction loans because permanent loans have less risk.`}
              helper="Typical: 0.25–1.0% • Lower than construction loans"
            >
              <PercentInput id="pl-orig" value={loan.origination_fee_pct}
                onChange={(v) => updateConfig(`${base}.origination_fee_pct`, v)} max={0.03} />
            </F>
          </div>
        </div>
      )}
    </SectionCard>
  );
}
