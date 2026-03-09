/**
 * Section3_Timing — Step 3: Project Timing
 *
 * Fields:
 *   - Land Close Date (required)
 *   - Sales Start Date (required, after land close)
 *   - Pre-sale % Required (condo/townhome/mixed_use only)
 *   - Construction Duration
 *   - Gap to Final Closing (condo only)
 *   - Draw Curve Type
 *   - BTR: Months to Stabilization, Hold Period
 *
 * Auto-calculated read-only summary:
 *   - Estimated construction start, construction end, final closing
 *   - Total project timeline in months
 */
import { useState, useMemo } from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { NumberInput, PercentInput, Select, DateInput } from '../ui';

// ── Tooltip ──────────────────────────────────────────────────────────────

function Tooltip({ text }: { text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex items-center">
      <button
        type="button"
        aria-label="More info"
        className="ml-1.5 inline-flex h-4 w-4 flex-shrink-0 items-center justify-center rounded-full text-xs focus:outline-none"
        style={{ backgroundColor: '#E5E7EB', color: '#6B7280' }}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
      >
        ?
      </button>
      {open && (
        <span
          className="absolute left-6 top-0 z-50 w-72 rounded-lg p-3 text-xs leading-relaxed shadow-xl"
          style={{ backgroundColor: '#1A1A2E', color: '#E5E7EB', whiteSpace: 'pre-line' }}
        >
          {text}
          <span className="absolute -left-1 top-2.5 h-2 w-2 rotate-45" style={{ backgroundColor: '#1A1A2E' }} />
        </span>
      )}
    </span>
  );
}

// ── Field wrapper ─────────────────────────────────────────────────────────

interface FieldProps {
  label:       string;
  id:          string;
  required?:   boolean;
  tooltip?:    string;
  helperText?: string;
  error?:      string;
  children:    React.ReactNode;
  className?:  string;
}

function Field({ label, id, required, tooltip, helperText, error, children, className }: FieldProps) {
  return (
    <div className={`flex flex-col gap-1 ${className ?? ''}`}>
      <div className="flex items-center">
        <label htmlFor={id} className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
          {label}
        </label>
        {required && (
          <span className="ml-0.5 text-xs font-bold leading-none" style={{ color: '#DC2626' }} aria-hidden>*</span>
        )}
        {tooltip && <Tooltip text={tooltip} />}
      </div>
      {children}
      {error ? (
        <p className="flex items-center gap-1 text-xs" style={{ color: '#DC2626' }}>
          <span>⚠</span> {error}
        </p>
      ) : helperText ? (
        <p className="text-xs" style={{ color: '#9CA3AF' }}>{helperText}</p>
      ) : null}
    </div>
  );
}

// ── Date helpers ──────────────────────────────────────────────────────────

/** Add `n` months to a YYYY-MM-DD string, returns YYYY-MM-DD */
function addMonths(dateStr: string, n: number): string {
  const [y, m] = dateStr.split('-').map(Number);
  const d = new Date(y, m - 1 + n, 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-01`;
}

/** Months between two YYYY-MM-DD strings (b - a) */
function monthsBetween(a: string, b: string): number {
  const [ay, am] = a.split('-').map(Number);
  const [by, bm] = b.split('-').map(Number);
  return (by - ay) * 12 + (bm - am);
}

/** Format YYYY-MM-DD → "Jan 2026" */
function fmtDate(dateStr: string): string {
  const [y, m] = dateStr.split('-').map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
}

// ── Constants ─────────────────────────────────────────────────────────────

const DRAW_CURVE_OPTIONS = [
  { value: 's_curve',      label: 'S-Curve (Recommended)' },
  { value: 'linear',       label: 'Linear (even draw)' },
  { value: 'front_loaded', label: 'Front-Loaded' },
  { value: 'back_loaded',  label: 'Back-Loaded' },
];

const TOOLTIPS = {
  land_close: `The date you acquire (or expect to acquire) the land. All model timing is relative to this date.\n\nMonth 0 of the model = land close date.`,
  sales_start: `When pre-sales/marketing begins. This triggers the deposit collection schedule.\n\nTypical: 1–3 months after land close for condos. BTR projects often start at land close.`,
  presale_pct: `The percentage of units that must be pre-sold before a construction lender will fund the construction loan. This is a standard condition in most construction loan term sheets.\n\nTypical range: 60–80% depending on the lender and market.\n\nHigher requirement = more sales risk before construction can start.`,
  construction_dur: `Total calendar months from first construction draw to substantial completion.\n\nTypical durations:\n  • 4–6-story wood-frame: 18–24 months\n  • 8–12-story concrete: 24–36 months\n  • High-rise (>12 floors): 36–54 months`,
  gap_to_closing: `Months between substantial completion and final unit closings. This covers:\n  • Occupancy permit processing (2–6 weeks)\n  • Deficiency/holdback resolution\n  • Buyer financing conditions\n\nTypical: 2–4 months for mid-rise condos.`,
  draw_curve: `How construction costs are drawn from the construction loan over time.\n\n  • S-Curve: Slow start, fast middle, slow finish. Most realistic for most projects.\n  • Linear: Equal draws each month. Simple but less accurate.\n  • Front-Loaded: Higher draws early (useful for large site prep or foundation work).\n  • Back-Loaded: Higher draws late (fit-out/finishing heavy projects).`,
  months_to_stab: `Months after construction completion to reach stabilized occupancy (typically 90%+).\n\nTypical: 6–18 months depending on market depth and lease-up pace.\n\nThis period has costs (property management, marketing, carry) but no full rent income yet.`,
  hold_period: `How long you plan to hold the stabilized BTR asset before selling.\n\nTypical: 3–7 years for value-add or development BTR.\n\nLonger holds reduce annualized IRR but increase total equity multiple in appreciating markets.`,
};

// ── Main component ────────────────────────────────────────────────────────

export function Section3_Timing() {
  const { config, updateConfig } = useProjectStore();
  const timing    = config.phases[0].timing;
  const unitMix   = config.phases[0].unit_mix;
  const assetType = config.asset_type;
  const isCondo   = assetType === 'condo' || assetType === 'townhome' || assetType === 'mixed_use';
  const isBtr     = assetType === 'btr';
  const base      = 'phases.0.timing';

  // ── Inline validation errors ─────────────────────────────────────────
  const [errors, setErrors] = useState<Partial<Record<string, string>>>({});

  function setError(key: string, msg: string | undefined) {
    setErrors((prev) => {
      if (msg === undefined) { const { [key]: _removed, ...rest } = prev; void _removed; return rest; }
      return { ...prev, [key]: msg };
    });
  }

  function validateSalesStart(v: string) {
    if (v <= timing.land_close_date) {
      setError('sales_start', 'Sales start must be after land close date');
    } else {
      setError('sales_start', undefined);
    }
  }

  // ── Estimated timeline (read-only display) ───────────────────────────
  const timeline = useMemo(() => {
    const landClose = timing.land_close_date;
    const salesStart = timing.sales_start_date;

    // Estimate construction start: assume 3.5 units/month absorption
    const totalUnits = unitMix.reduce((s, u) => s + u.count, 0);
    const unitsNeeded = Math.ceil(totalUnits * timing.presale_pct_required);
    const absorptionRate = 3.5; // units/month (industry default)
    const presaleMonths = isCondo ? Math.ceil(unitsNeeded / absorptionRate) : 0;
    const constructionStart = addMonths(salesStart, presaleMonths);

    const constructionEnd  = addMonths(constructionStart, timing.construction_duration_mo);
    const finalClosing     = isBtr
      ? addMonths(constructionEnd, timing.months_to_stabilization + Math.round(timing.hold_period_years * 12))
      : addMonths(constructionEnd, timing.gap_to_closing_mo);

    const totalMonths = monthsBetween(landClose, finalClosing);

    return { landClose, salesStart, constructionStart, constructionEnd, finalClosing, totalMonths };
  }, [timing, unitMix, isCondo, isBtr]);

  return (
    <div className="space-y-6">

      {/* ── Date inputs ─────────────────────────────────────────────── */}
      <div>
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Key Dates
        </h2>

        <div className="grid grid-cols-2 gap-x-6 gap-y-5">
          <Field
            label="Land Close Date"
            id="t-land"
            required
            tooltip={TOOLTIPS.land_close}
            helperText="Date you acquire (or expect to acquire) the land"
          >
            <DateInput
              id="t-land"
              value={timing.land_close_date}
              onChange={(v) => {
                updateConfig(`${base}.land_close_date`, v);
                // Re-validate sales start against new land close
                if (timing.sales_start_date <= v) {
                  setError('sales_start', 'Sales start must be after land close date');
                } else {
                  setError('sales_start', undefined);
                }
              }}
            />
          </Field>

          <Field
            label="Sales Start Date"
            id="t-sales"
            required
            tooltip={TOOLTIPS.sales_start}
            helperText="Typical: 1–3 months after land close • When pre-sales/marketing begins"
            error={errors.sales_start}
          >
            <DateInput
              id="t-sales"
              value={timing.sales_start_date}
              onChange={(v) => {
                updateConfig(`${base}.sales_start_date`, v);
                validateSalesStart(v);
              }}
            />
          </Field>
        </div>
      </div>

      {/* ── Construction schedule ───────────────────────────────────── */}
      <div>
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Construction Schedule
        </h2>

        <div className="grid grid-cols-2 gap-x-6 gap-y-5">
          {isCondo && (
            <Field
              label="Pre-Sale % Required"
              id="t-presale"
              required
              tooltip={TOOLTIPS.presale_pct}
              helperText="Typical: 60–80% • Lender pre-sales condition before construction funding"
            >
              <PercentInput
                id="t-presale"
                value={timing.presale_pct_required}
                onChange={(v) => updateConfig(`${base}.presale_pct_required`, v)}
                min={0} max={1.0}
              />
            </Field>
          )}

          <Field
            label="Construction Duration"
            id="t-const"
            required
            tooltip={TOOLTIPS.construction_dur}
            helperText="Typical: 18–24 (wood-frame), 24–36 (concrete high-rise) • calendar months"
          >
            <NumberInput
              id="t-const"
              value={timing.construction_duration_mo}
              onChange={(v) => updateConfig(`${base}.construction_duration_mo`, v)}
              min={6} max={60} step={1} suffix="mo"
            />
          </Field>

          {isCondo && (
            <Field
              label="Gap to Final Closing"
              id="t-gap"
              required
              tooltip={TOOLTIPS.gap_to_closing}
              helperText="Typical: 2–4 months • Occupancy permits, deficiency resolution, buyer conditions"
            >
              <NumberInput
                id="t-gap"
                value={timing.gap_to_closing_mo}
                onChange={(v) => updateConfig(`${base}.gap_to_closing_mo`, v)}
                min={0} max={12} step={1} suffix="mo"
              />
            </Field>
          )}

          <Field
            label="Draw Curve Type"
            id="t-draw"
            required
            tooltip={TOOLTIPS.draw_curve}
            helperText="How construction costs are drawn from the loan over time"
          >
            <Select
              id="t-draw"
              value={timing.draw_curve_type}
              onChange={(v) => updateConfig(`${base}.draw_curve_type`, v)}
              options={DRAW_CURVE_OPTIONS}
            />
          </Field>
        </div>
      </div>

      {/* ── BTR-specific ─────────────────────────────────────────────── */}
      {isBtr && (
        <div>
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
            BTR Hold Strategy
          </h2>

          <div className="grid grid-cols-2 gap-x-6 gap-y-5">
            <Field
              label="Months to Stabilization"
              id="t-stab"
              required
              tooltip={TOOLTIPS.months_to_stab}
              helperText="Typical: 6–18 months • Time after construction to reach 90%+ occupancy"
            >
              <NumberInput
                id="t-stab"
                value={timing.months_to_stabilization}
                onChange={(v) => updateConfig(`${base}.months_to_stabilization`, v)}
                min={3} max={36} step={1} suffix="mo"
              />
            </Field>

            <Field
              label="Hold Period"
              id="t-hold"
              required
              tooltip={TOOLTIPS.hold_period}
              helperText="Typical: 3–7 years • Duration before disposition/exit"
            >
              <NumberInput
                id="t-hold"
                value={timing.hold_period_years}
                onChange={(v) => updateConfig(`${base}.hold_period_years`, v)}
                min={1} max={15} step={0.5} suffix="yrs"
              />
            </Field>
          </div>
        </div>
      )}

      {/* ── Auto-calculated timeline ────────────────────────────────── */}
      <div className="rounded-xl border p-4" style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}>
        <p className="mb-3 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Estimated Project Timeline
        </p>

        {/* Timeline row */}
        <div className="flex items-stretch gap-0 overflow-x-auto">
          <TimelineNode
            label="Land Close"
            date={fmtDate(timeline.landClose)}
            color="#1F4981"
            first
          />
          <TimelineConnector label="sales & pre-sales" />
          <TimelineNode
            label={isBtr ? 'Sales Start' : 'Est. Construction Start'}
            date={fmtDate(isBtr ? timeline.salesStart : timeline.constructionStart)}
            color="#374151"
          />
          <TimelineConnector label={`${timing.construction_duration_mo} mo construction`} />
          <TimelineNode
            label="Construction End"
            date={fmtDate(timeline.constructionEnd)}
            color="#374151"
          />
          {isCondo && (
            <>
              <TimelineConnector label={`${timing.gap_to_closing_mo} mo gap`} />
              <TimelineNode
                label="Final Closing"
                date={fmtDate(timeline.finalClosing)}
                color="#16A34A"
              />
            </>
          )}
          {isBtr && (
            <>
              <TimelineConnector label={`${timing.months_to_stabilization} mo lease-up`} />
              <TimelineNode
                label="Stabilized"
                date={fmtDate(addMonths(timeline.constructionEnd, timing.months_to_stabilization))}
                color="#374151"
              />
              <TimelineConnector label={`${Math.round(timing.hold_period_years * 12)} mo hold`} />
              <TimelineNode
                label="Exit / Disposition"
                date={fmtDate(timeline.finalClosing)}
                color="#16A34A"
              />
            </>
          )}
        </div>

        {/* Summary line */}
        <p className="mt-3 text-xs" style={{ color: '#6B7280' }}>
          Total project timeline:{' '}
          <span className="font-mono font-semibold" style={{ color: '#1F4981' }}>
            ~{timeline.totalMonths} months
          </span>{' '}
          from land close to{' '}
          {isBtr ? 'exit' : 'final closing'}
          {isCondo && (
            <span style={{ color: '#9CA3AF' }}>
              {' '}· Construction start is estimated at{' '}
              {Math.ceil(unitMix.reduce((s, u) => s + u.count, 0) * timing.presale_pct_required / 3.5)} months of
              pre-sales (≈3.5 units/mo absorption)
            </span>
          )}
        </p>
      </div>

    </div>
  );
}

// ── Timeline sub-components ───────────────────────────────────────────────

function TimelineNode({
  label, date, color, first,
}: { label: string; date: string; color: string; first?: boolean }) {
  return (
    <div className="flex flex-shrink-0 flex-col items-center gap-1" style={{ minWidth: first ? '90px' : '100px' }}>
      <div
        className="h-3 w-3 rounded-full ring-2 ring-white"
        style={{ backgroundColor: color }}
      />
      <span className="text-center text-xs font-semibold leading-tight" style={{ color }}>
        {date}
      </span>
      <span className="text-center text-xs leading-tight" style={{ color: '#9CA3AF', maxWidth: '90px' }}>
        {label}
      </span>
    </div>
  );
}

function TimelineConnector({ label }: { label: string }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-start gap-1 pt-1">
      <div className="h-0.5 w-full" style={{ backgroundColor: '#D1D5DB' }} />
      <span className="text-center text-xs leading-tight" style={{ color: '#9CA3AF', whiteSpace: 'nowrap' }}>
        {label}
      </span>
    </div>
  );
}
