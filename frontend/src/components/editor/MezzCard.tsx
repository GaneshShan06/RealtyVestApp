import { useState }          from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { Toggle, PercentInput, DollarInput, Select } from '../ui';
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

const STRUCTURE_OPTIONS = [
  { value: 'mezz_debt',        label: 'Mezzanine Debt' },
  { value: 'preferred_equity', label: 'Preferred Equity' },
];

const PAYMENT_OPTIONS = [
  { value: 'cash_pay', label: 'Cash Pay' },
  { value: 'pik',      label: 'PIK (Accruing)' },
  { value: 'hybrid',   label: 'Hybrid (partial cash / PIK)' },
];

export function MezzCard() {
  const { config, updateConfig } = useProjectStore();
  const mezz = config.phases[0].financing.mezz;
  const base  = 'phases.0.financing.mezz';

  const fmtM = (n: number) => n >= 1_000_000
    ? `$${(n / 1_000_000).toFixed(2)}M`
    : `$${Math.round(n / 1_000).toLocaleString()}K`;

  return (
    <SectionCard
      title="Mezzanine / Preferred Equity"
      description="Optional subordinate capital between senior debt and sponsor equity. Enable to include in the capital stack."
      action={
        <Toggle
          checked={mezz.enabled}
          onChange={(v) => updateConfig(`${base}.enabled`, v)}
          label={mezz.enabled ? 'Enabled' : 'Disabled'}
        />
      }
    >
      {mezz.enabled && (
        <div className="space-y-4">
          {/* Amount banner */}
          <div className="rounded-lg px-3 py-2 text-xs" style={{ backgroundColor: '#EFF6FF', color: '#1D4ED8' }}>
            {mezz.structure === 'preferred_equity' ? 'Preferred equity' : 'Mezz loan'}:{' '}
            <span className="font-mono font-semibold">{fmtM(mezz.amount)}</span>
            {' '}@ <span className="font-mono font-semibold">{(mezz.rate * 100).toFixed(1)}%</span> annual
            {mezz.payment_type === 'pik' ? ' (PIK — accruing)' : mezz.payment_type === 'cash_pay' ? ' (cash pay)' : ' (hybrid)'}
          </div>

          <div className="grid grid-cols-2 gap-x-6 gap-y-4">
            <F label="Structure" id="mz-struct"
              tip={`Mezzanine Debt: a fixed-rate loan secured by a pledge of equity (2nd position behind senior debt). Repaid with interest at exit or refinance.\n\nPreferred Equity: an equity-like instrument with a preferred return. Sits below mezz debt but ahead of common equity. May participate in upside.`}
            >
              <Select id="mz-struct" value={mezz.structure}
                onChange={(v) => updateConfig(`${base}.structure`, v)}
                options={STRUCTURE_OPTIONS} />
            </F>

            <F label="Amount" id="mz-amount"
              tip={`Total mezz/preferred equity commitment.\n\nThis fills the gap between the senior construction loan and sponsor equity. Sizes the "mezz slice" of the capital stack.`}
              helper="Fills gap between senior debt and sponsor equity"
            >
              <DollarInput id="mz-amount" value={mezz.amount}
                onChange={(v) => updateConfig(`${base}.amount`, v)} />
            </F>

            <F label="Rate (Annual)" id="mz-rate"
              tip={`Annual coupon or preferred return rate.\n\nTypical: 10–14% for mezz debt; 8–12% for preferred equity.\n\nPaid in cash monthly, accrued (PIK), or a combination.`}
              helper="Typical: 10–15% for mezz; 8–12% for pref equity"
            >
              <PercentInput id="mz-rate" value={mezz.rate}
                onChange={(v) => updateConfig(`${base}.rate`, v)} max={0.30} />
            </F>

            <F label="Payment Type" id="mz-pay"
              tip={`How interest/preferred return is paid:\n\n• Cash Pay: paid monthly in cash\n• PIK (Payment-in-Kind): interest accrues and compounds — no cash payments until exit\n• Hybrid: a portion is paid in cash, the rest accrues`}
              helper="PIK = accrues to balance, no monthly cash payments"
            >
              <Select id="mz-pay" value={mezz.payment_type}
                onChange={(v) => updateConfig(`${base}.payment_type`, v)}
                options={PAYMENT_OPTIONS} />
            </F>

            {mezz.payment_type === 'hybrid' && (
              <F label="Cash-Pay Fraction" id="mz-cash-pct"
                tip={`For hybrid structures: what % of the periodic interest is paid in cash (vs. PIK'd to the balance).`}
                helper="% of periodic interest paid in cash"
              >
                <PercentInput id="mz-cash-pct" value={mezz.cash_pay_pct}
                  onChange={(v) => updateConfig(`${base}.cash_pay_pct`, v)} />
              </F>
            )}

            <F label="Origination Fee" id="mz-orig"
              tip={`Upfront fee paid to the mezz lender at closing as a % of the commitment.\n\nTypical: 1–2%.`}
              helper="Typical: 1–2% • Paid at funding"
            >
              <PercentInput id="mz-orig" value={mezz.origination_fee_pct}
                onChange={(v) => updateConfig(`${base}.origination_fee_pct`, v)} max={0.05} />
            </F>
          </div>
        </div>
      )}
    </SectionCard>
  );
}
