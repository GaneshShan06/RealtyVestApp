/**
 * Timing — Step 3: Project Timing
 *
 * Fields (per UI_DEFAULTS_VALIDATION.md §3):
 *   Land Close Date · Sales Start Date · Pre-sale % · Construction Duration
 *   Gap to Final Closing · Draw Curve · (BTR) Months to Stabilization · Hold Period
 *
 * Auto-calculated: est. construction start, construction end, final closing, total months
 */
import { useState, useMemo } from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { NumberInput, PercentInput, Select, DateInput } from '../ui';

// ── Shared primitives ────────────────────────────────────────────────────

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

interface FieldProps {
  label: string; id: string; required?: boolean; tip?: string;
  helper?: string; error?: string; children: React.ReactNode; className?: string;
}
function Field({ label, id, required, tip, helper, error, children, className }: FieldProps) {
  return (
    <div className={`flex flex-col gap-1 ${className ?? ''}`}>
      <div className="flex items-center">
        <label htmlFor={id} className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
          {label}
        </label>
        {required && <span className="ml-0.5 text-xs font-bold" style={{ color: '#DC2626' }}>*</span>}
        {tip && <Tip text={tip} />}
      </div>
      {children}
      {error
        ? <p className="text-xs" style={{ color: '#DC2626' }}>⚠ {error}</p>
        : helper
          ? <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>
          : null}
    </div>
  );
}

// ── Date helpers ──────────────────────────────────────────────────────────

function addMonths(d: string, n: number): string {
  const [y, m] = d.split('-').map(Number);
  const dt = new Date(y, m - 1 + n, 1);
  return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-01`;
}
function monthsBetween(a: string, b: string): number {
  const [ay, am] = a.split('-').map(Number);
  const [by, bm] = b.split('-').map(Number);
  return (by - ay) * 12 + (bm - am);
}
function fmtMon(d: string): string {
  const [y, m] = d.split('-').map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
}

// ── Constants ─────────────────────────────────────────────────────────────

const DRAW_CURVE_OPTIONS = [
  { value: 's_curve',      label: 'S-Curve (Recommended)' },
  { value: 'linear',       label: 'Linear (even draw)' },
  { value: 'front_loaded', label: 'Front-Loaded' },
  { value: 'back_loaded',  label: 'Back-Loaded' },
];

// ── Component ─────────────────────────────────────────────────────────────

export function Timing() {
  const { config, updateConfig } = useProjectStore();
  const timing  = config.phases[0].timing;
  const unitMix = config.phases[0].unit_mix;
  const asset   = config.asset_type;
  const isCondo = asset === 'condo' || asset === 'townhome' || asset === 'mixed_use';
  const isBtr   = asset === 'btr';
  const base    = 'phases.0.timing';

  const [salesErr, setSalesErr] = useState<string | undefined>();

  function validateSales(val: string, landClose: string) {
    setSalesErr(val < landClose ? 'Must be after land close date' : undefined);
  }

  const presaleErr  = isCondo && timing.presale_pct_required === 0 ? 'Pre-sale % is required for condo projects' : undefined;
  const constDurErr = timing.construction_duration_mo < 6 ? 'Construction duration must be at least 6 months' : undefined;

  // ── Estimated timeline ──────────────────────────────────────────────
  const tl = useMemo(() => {
    const totalUnits   = unitMix.reduce((s, u) => s + u.count, 0);
    const presaleMo    = isCondo ? Math.ceil(totalUnits * timing.presale_pct_required / 3.5) : 0;
    const constStart   = addMonths(timing.sales_start_date, presaleMo);
    const constEnd     = addMonths(constStart, timing.construction_duration_mo);
    const finalDate    = isBtr
      ? addMonths(constEnd, timing.months_to_stabilization + Math.round(timing.hold_period_years * 12))
      : addMonths(constEnd, timing.gap_to_closing_mo);
    return {
      landClose:    timing.land_close_date,
      salesStart:   timing.sales_start_date,
      constStart,
      constEnd,
      finalDate,
      totalMonths:  monthsBetween(timing.land_close_date, finalDate),
    };
  }, [timing, unitMix, isCondo, isBtr]);

  return (
    <div className="space-y-6">

      {/* ── Key Dates ───────────────────────────────────────────── */}
      <section>
        <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Key Dates
        </h2>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">
          <Field label="Land Close Date" id="t-land" required
            tip="Month of land acquisition. All model timing is relative to this date. Month 0 = land close."
            helper="Date you acquire (or expect to acquire) the land"
          >
            <DateInput id="t-land" value={timing.land_close_date}
              onChange={(v) => {
                updateConfig(`${base}.land_close_date`, v);
                validateSales(timing.sales_start_date, v);
              }}
            />
          </Field>

          <Field label="Sales Start Date" id="t-sales" required
            tip="When pre-sales / marketing begins. Triggers the deposit collection schedule.\n\nTypical: 1–3 months after land close for condos."
            helper="Typical: 1–3 months after land close • When pre-sales begin"
            error={salesErr}
          >
            <DateInput id="t-sales" value={timing.sales_start_date}
              onChange={(v) => {
                updateConfig(`${base}.sales_start_date`, v);
                validateSales(v, timing.land_close_date);
              }}
            />
          </Field>
        </div>
      </section>

      {/* ── Construction Schedule ───────────────────────────────── */}
      <section>
        <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Construction Schedule
        </h2>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          {isCondo && (
            <Field label="Pre-Sale % Required" id="t-presale" required
              tip="% of units pre-sold before construction lender funds the loan.\n\nTypical: 60–80%. Higher = more sales risk before construction starts."
              helper="Typical: 60–80% • Lender pre-sales condition"
              error={presaleErr}
            >
              <PercentInput id="t-presale" value={timing.presale_pct_required}
                onChange={(v) => updateConfig(`${base}.presale_pct_required`, v)}
                min={0.01} max={1.0}
              />
            </Field>
          )}

          <Field label="Construction Duration" id="t-const" required
            tip="Total calendar months from first draw to substantial completion.\n\n• Wood-frame (4–6 stories): 18–24 months\n• Concrete mid-rise: 24–36 months\n• High-rise: 36–54 months"
            helper="Typical: 18–24 mo (wood-frame), 24–36 mo (concrete)"
            error={constDurErr}
          >
            <NumberInput id="t-const" value={timing.construction_duration_mo}
              onChange={(v) => updateConfig(`${base}.construction_duration_mo`, v)}
              min={6} max={60} step={1} suffix="mo"
            />
          </Field>

          {isCondo && (
            <Field label="Gap to Final Closing" id="t-gap" required
              tip="Months between substantial completion and final unit closings.\nCovers: occupancy permits, deficiency resolution, buyer conditions.\n\nTypical: 2–4 months."
              helper="Typical: 2–4 months • Permits, deficiencies, buyer conditions"
            >
              <NumberInput id="t-gap" value={timing.gap_to_closing_mo}
                onChange={(v) => updateConfig(`${base}.gap_to_closing_mo`, v)}
                min={0} max={12} step={1} suffix="mo"
              />
            </Field>
          )}

          <Field label="Draw Curve Type" id="t-draw" required
            tip="How construction costs are drawn from the loan over time.\n\n• S-Curve: slow start, fast middle, slow finish (most realistic)\n• Linear: equal draws each month\n• Front-Loaded: higher draws early (large site prep)\n• Back-Loaded: higher draws late (fit-out heavy)"
            helper="S-Curve is most realistic for most projects"
          >
            <Select id="t-draw" value={timing.draw_curve_type}
              onChange={(v) => updateConfig(`${base}.draw_curve_type`, v)}
              options={DRAW_CURVE_OPTIONS}
            />
          </Field>
        </div>
      </section>

      {/* ── BTR Hold Strategy ───────────────────────────────────── */}
      {isBtr && (
        <section>
          <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
            BTR Hold Strategy
          </h2>
          <div className="grid grid-cols-2 gap-x-6 gap-y-5">
            <Field label="Months to Stabilization" id="t-stab" required
              tip="Months after construction to reach 90%+ occupancy.\n\nTypical: 6–18 months depending on market depth."
              helper="Typical: 6–18 months • Time to reach 90%+ occupancy"
            >
              <NumberInput id="t-stab" value={timing.months_to_stabilization}
                onChange={(v) => updateConfig(`${base}.months_to_stabilization`, v)}
                min={3} max={36} step={1} suffix="mo"
              />
            </Field>

            <Field label="Hold Period" id="t-hold" required
              tip="How long you hold the stabilized BTR asset before selling.\n\nTypical: 3–7 years for development BTR. Longer = higher EM, lower annualized IRR."
              helper="Typical: 3–7 years • Duration before disposition"
            >
              <NumberInput id="t-hold" value={timing.hold_period_years}
                onChange={(v) => updateConfig(`${base}.hold_period_years`, v)}
                min={1} max={15} step={0.5} suffix="yrs"
              />
            </Field>
          </div>
        </section>
      )}

      {/* ── Timeline Visualization ──────────────────────────────── */}
      <div className="rounded-xl border p-4" style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}>
        <p className="mb-3 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Estimated Project Timeline
        </p>

        <div className="flex items-start gap-0 overflow-x-auto">
          <TNode label="Land Close"  date={fmtMon(tl.landClose)}   navy first />
          <TConn label="pre-sales" />
          {isCondo && <><TNode label="Est. Const. Start" date={fmtMon(tl.constStart)} /><TConn label={`${timing.construction_duration_mo} mo const`} /></>}
          {isBtr   && <><TNode label="Sales Start" date={fmtMon(tl.salesStart)} /><TConn label={`${timing.construction_duration_mo} mo const`} /></>}
          <TNode label="Const. End" date={fmtMon(tl.constEnd)} />
          {isCondo && (
            <><TConn label={`${timing.gap_to_closing_mo} mo gap`} /><TNode label="Final Closing" date={fmtMon(tl.finalDate)} green /></>
          )}
          {isBtr && (
            <>
              <TConn label={`${timing.months_to_stabilization} mo lease-up`} />
              <TNode label="Stabilized" date={fmtMon(addMonths(tl.constEnd, timing.months_to_stabilization))} />
              <TConn label={`${Math.round(timing.hold_period_years * 12)} mo hold`} />
              <TNode label="Exit" date={fmtMon(tl.finalDate)} green />
            </>
          )}
        </div>

        <p className="mt-3 text-xs" style={{ color: '#6B7280' }}>
          Total timeline:{' '}
          <span className="font-mono font-semibold" style={{ color: '#1F4981' }}>~{tl.totalMonths} months</span>
          {' '}from land close to {isBtr ? 'exit' : 'final closing'}
          {isCondo && (
            <span style={{ color: '#9CA3AF' }}>
              {' '}· Construction start estimated at {Math.ceil(unitMix.reduce((s, u) => s + u.count, 0) * timing.presale_pct_required / 3.5)} months of pre-sales (≈3.5 units/mo)
            </span>
          )}
        </p>
      </div>

    </div>
  );
}

// ── Timeline nodes ────────────────────────────────────────────────────────

function TNode({ label, date, navy, green, first }: { label: string; date: string; navy?: boolean; green?: boolean; first?: boolean }) {
  const color = navy ? '#1F4981' : green ? '#16A34A' : '#374151';
  return (
    <div className="flex flex-shrink-0 flex-col items-center gap-1" style={{ minWidth: first ? '80px' : '90px' }}>
      <div className="h-3 w-3 rounded-full ring-2 ring-white" style={{ backgroundColor: color }} />
      <span className="text-center font-mono text-xs font-semibold" style={{ color }}>{date}</span>
      <span className="text-center text-xs leading-tight" style={{ color: '#9CA3AF', maxWidth: '85px' }}>{label}</span>
    </div>
  );
}

function TConn({ label }: { label: string }) {
  return (
    <div className="flex flex-1 flex-col items-center gap-1 pt-1.5">
      <div className="h-0.5 w-full" style={{ backgroundColor: '#D1D5DB' }} />
      <span className="whitespace-nowrap text-center text-xs" style={{ color: '#9CA3AF' }}>{label}</span>
    </div>
  );
}
