/**
 * Costs — Step 4: Development Costs
 *
 * Fields (per UI_DEFAULTS_VALIDATION.md §4):
 *   Land Cost · Hard Cost/SF · Contingency · Soft Cost% · Dev Fee · Commission
 *   Marketing · Closing Costs · Builder Warranty · Impact Fees · Transfer Tax
 *   Property Tax · Insurance · Inflation Rate · (BTR) FF&E · OpEx · Cap Rate · Disp Cost
 *
 * Read-only summary: GFA · Hard Costs · Soft Costs · Total · Cost/Unit · Cost/SF
 */
import { useMemo, useState }  from 'react';
import { useProjectStore }    from '../../store/projectStore';
import { PercentInput, NumberInput, DollarInput } from '../ui';

// ── Primitives ────────────────────────────────────────────────────────────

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

function Field({ label, id, required, tip, helper, error, warning, children, className }: {
  label: string; id: string; required?: boolean; tip?: string; helper?: string;
  error?: string; warning?: string; children: React.ReactNode; className?: string;
}) {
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
        : warning
          ? <p className="text-xs font-medium" style={{ color: '#B45309' }}>⚠ {warning}</p>
          : helper
            ? <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>
            : null}
    </div>
  );
}

function SH({ children }: { children: React.ReactNode }) {
  return <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>{children}</h2>;
}

const fmtM = (n: number) => n >= 1_000_000 ? `$${(n / 1_000_000).toFixed(2)}M` : `$${Math.round(n / 1_000).toLocaleString()}K`;

// ── Component ─────────────────────────────────────────────────────────────

export function Costs() {
  const { config, updateConfig } = useProjectStore();
  const costs   = config.phases[0].costs;
  const unitMix = config.phases[0].unit_mix;
  const isBtr   = config.asset_type === 'btr';
  const base    = 'phases.0.costs';

  const totalUnits = unitMix.reduce((s, u) => s + u.count, 0);
  const totalNetSF = unitMix.reduce((s, u) => s + u.count * u.avg_sf, 0);

  const landCostErr = costs.land_cost <= 0 ? 'Land cost is required' : undefined;
  const capRateErr  = isBtr && costs.exit_cap_rate < 0.005 ? 'Exit cap rate must be at least 0.5%' : undefined;

  const summary = useMemo(() => {
    const gfa       = costs.efficiency_ratio > 0 ? totalNetSF / costs.efficiency_ratio : 0;
    const hardTotal = gfa * costs.hard_cost_per_sf * (1 + costs.hard_cost_contingency_pct);
    const softTotal = hardTotal * costs.soft_cost_pct;
    const grossRev  = unitMix.reduce((s, u) => s + u.count * u.avg_sf * u.base_price_per_sf, 0);
    const commissions = grossRev * (costs.sales_commission_pct + costs.closing_costs_pct + costs.transfer_tax_pct);
    const perUnit   = (costs.impact_fees_per_unit + costs.builder_warranty_per_unit) * totalUnits;
    const carryEst  = costs.property_tax_annual + costs.insurance_annual;
    const subTotal  = costs.land_cost + hardTotal + softTotal + costs.marketing_total + perUnit + carryEst;
    const devFee    = subTotal * costs.developer_fee_pct;
    const total     = subTotal + devFee + commissions;
    return {
      gfa,
      hardTotal,
      softTotal,
      total,
      costPerUnit: totalUnits > 0 ? total / totalUnits : 0,
      costPerSf:   gfa > 0 ? total / gfa : 0,
    };
  }, [costs, unitMix, totalNetSF, totalUnits]);

  const hardCostWarn = (costs.hard_cost_per_sf < 120 || costs.hard_cost_per_sf > 500)
    ? 'Outside typical $120–$500/SF range' : undefined;
  const devFeeWarn   = costs.developer_fee_pct > 0.06
    ? 'Above 6% is unusually high — typical: 3–5%' : undefined;
  const landRatio    = summary.total > 0 ? costs.land_cost / summary.total : 0;
  const landPctWarn  = costs.land_cost > 0 && landRatio > 0.30
    ? `Land is ${(landRatio * 100).toFixed(0)}% of total cost — above 30% compresses yield` : undefined;

  return (
    <div className="space-y-6">

      {/* 1. Land & Hard Costs */}
      <section>
        <SH>Land &amp; Hard Costs</SH>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field label="Land Cost" id="c-land" required
            tip="Total land acquisition cost.\n\nAs % of total cost: 10–20% is typical. Land >25% is a warning sign for yield."
            helper={`Total acquisition price • Typical: ${fmtM(80_000 * totalUnits)}–${fmtM(200_000 * totalUnits)}`}
            error={landCostErr}
            warning={landPctWarn}
          >
            <DollarInput id="c-land" value={costs.land_cost}
              onChange={(v) => updateConfig(`${base}.land_cost`, v)} min={1000} />
          </Field>

          <Field label="Hard Cost per SF" id="c-hard" required
            tip="Direct construction cost per gross floor area SF.\n\n• Wood-frame: $180–$280/SF\n• Concrete mid-rise: $250–$400/SF\n• High-rise: $350–$550/SF"
            helper="Typical: $180–$280 (wood-frame), $250–$400 (concrete)"
            warning={hardCostWarn}
          >
            <NumberInput id="c-hard" value={costs.hard_cost_per_sf}
              onChange={(v) => updateConfig(`${base}.hard_cost_per_sf`, v)}
              min={50} max={1000} step={5} prefix="$" suffix="/SF" />
          </Field>

          <Field label="Hard Cost Contingency" id="c-cont"
            tip="Buffer for unexpected overruns on hard costs.\n\nAdded on top of your estimate. Not included in the $/SF figure."
            helper="Typical: 3–7% • Added on top of hard cost estimate"
          >
            <PercentInput id="c-cont" value={costs.hard_cost_contingency_pct}
              onChange={(v) => updateConfig(`${base}.hard_cost_contingency_pct`, v)}
              max={0.25} />
          </Field>

          <Field label="Efficiency Ratio" id="c-eff" required
            tip="Net sellable/rentable SF ÷ total GFA.\n\nThe remainder is corridors, lobbies, stairs, and mechanical rooms.\n\nTypical: 82–88% residential towers; 75–82% podium buildings."
            helper={`Net SF ÷ GFA • Currently: ${totalNetSF.toLocaleString()} net ÷ ${Math.round(summary.gfa).toLocaleString()} GFA`}
          >
            <PercentInput id="c-eff" value={costs.efficiency_ratio}
              onChange={(v) => updateConfig(`${base}.efficiency_ratio`, v)}
              min={0.50} max={0.95} />
          </Field>
        </div>
      </section>

      {/* 2. Soft Costs & Fees */}
      <section>
        <SH>Soft Costs &amp; Fees</SH>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field label="Soft Cost %" id="c-soft"
            tip="Architecture, engineering, permits, legal, and project management as % of hard costs.\n\nTypical: 8–12%; up to 15% in high-permit jurisdictions."
            helper="Typical: 8–15% • % of hard costs"
          >
            <PercentInput id="c-soft" value={costs.soft_cost_pct}
              onChange={(v) => updateConfig(`${base}.soft_cost_pct`, v)} max={0.30} />
          </Field>

          <Field label="Developer Fee" id="c-dev"
            tip="Sponsor management fee as % of total project cost (exc. commissions).\n\nTypical: 3–5%. This is compensation for managing the development, not equity profit."
            helper="Typical: 3–5% • % of total project cost"
            warning={devFeeWarn}
          >
            <PercentInput id="c-dev" value={costs.developer_fee_pct}
              onChange={(v) => updateConfig(`${base}.developer_fee_pct`, v)} max={0.10} />
          </Field>

          <Field label="Sales Commission" id="c-comm"
            tip="Real estate brokerage commission as % of gross revenue.\n\nTypical: 2–4% for new construction condos."
            helper="Typical: 2–4% • % of gross sale revenue"
          >
            <PercentInput id="c-comm" value={costs.sales_commission_pct}
              onChange={(v) => updateConfig(`${base}.sales_commission_pct`, v)} max={0.10} />
          </Field>

          <Field label="Marketing Budget" id="c-mkt"
            tip="Total marketing and sales centre costs.\n\nTypical: $3,000–$8,000 per unit (model suites, advertising, events)."
            helper={`Typical: ${fmtM(3_000 * totalUnits)}–${fmtM(8_000 * totalUnits)} for ${totalUnits} units`}
          >
            <DollarInput id="c-mkt" value={costs.marketing_total}
              onChange={(v) => updateConfig(`${base}.marketing_total`, v)} />
          </Field>
        </div>
      </section>

      {/* 3. Per-Unit & Government Fees */}
      <section>
        <SH>Per-Unit &amp; Government Fees</SH>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field label="Closing Costs" id="c-close"
            tip="Buyer-side closing costs borne by seller as % of gross revenue.\n\nTypical: 1–2%."
            helper="Typical: 1–2% • % of gross sale revenue"
          >
            <PercentInput id="c-close" value={costs.closing_costs_pct}
              onChange={(v) => updateConfig(`${base}.closing_costs_pct`, v)} max={0.05} />
          </Field>

          <Field label="Builder Warranty" id="c-warranty"
            tip="Post-closing warranty reserve per unit covering deficiencies for 1–2 years.\n\nTypical: $1,500–$3,000 per unit."
            helper="Typical: $1,500–$3,000 per unit"
          >
            <DollarInput id="c-warranty" value={costs.builder_warranty_per_unit}
              onChange={(v) => updateConfig(`${base}.builder_warranty_per_unit`, v)} step={100} />
          </Field>

          <Field label="Impact Fees" id="c-impact"
            tip="Municipal development impact fees per unit.\n\nHighly variable: $2K–$5K Sun Belt; $15K–$30K California/Northeast."
            helper={`Typical: $2K–$30K/unit • Total: ${fmtM(costs.impact_fees_per_unit * totalUnits)} for ${totalUnits} units`}
          >
            <DollarInput id="c-impact" value={costs.impact_fees_per_unit}
              onChange={(v) => updateConfig(`${base}.impact_fees_per_unit`, v)} step={500} />
          </Field>

          <Field label="Transfer Tax" id="c-transfer"
            tip="State/county transfer tax on sale proceeds. Auto-set by state selection in Section 1.\n\nExamples: TX 0%, FL ~0.4%, NY ~1.4%."
            helper="Auto-set by state in Section 1 • Varies 0%–1.4%+"
          >
            <PercentInput id="c-transfer" value={costs.transfer_tax_pct}
              onChange={(v) => updateConfig(`${base}.transfer_tax_pct`, v)} max={0.05} />
          </Field>
        </div>
      </section>

      {/* 4. Carry Costs */}
      <section>
        <SH>Carry Costs (During Construction)</SH>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field label="Property Tax (Annual)" id="c-ptax"
            tip="Annual property tax on the land during construction. Assessed on land value only (pre-improvement). Confirm rate with your local assessor."
            helper="Annual tax on land value during construction"
          >
            <DollarInput id="c-ptax" value={costs.property_tax_annual}
              onChange={(v) => updateConfig(`${base}.property_tax_annual`, v)} />
          </Field>

          <Field label="Insurance (Annual)" id="c-ins"
            tip="Builder's risk insurance annual premium.\n\nTypical: $800–$1,200 per unit per year, or ~0.1–0.15% of hard costs."
            helper={`Builder's risk insurance • Typical: ${fmtM(800 * totalUnits)}–${fmtM(1200 * totalUnits)}/yr`}
          >
            <DollarInput id="c-ins" value={costs.insurance_annual}
              onChange={(v) => updateConfig(`${base}.insurance_annual`, v)} />
          </Field>

          <Field label="Cost Inflation Rate" id="c-infl"
            tip="Annual inflation applied to hard costs over the construction period.\n\nTypical: 2–5%. Models cost escalation on materials and labour."
            helper="Typical: 2–5% • Annual escalation on hard costs"
          >
            <PercentInput id="c-infl" value={costs.inflation_rate}
              onChange={(v) => updateConfig(`${base}.inflation_rate`, v)} max={0.15} />
          </Field>
        </div>
      </section>

      {/* 5. BTR Operating & Exit */}
      {isBtr && (
        <section>
          <SH>BTR Operating &amp; Exit Assumptions</SH>
          <div className="grid grid-cols-2 gap-x-6 gap-y-5">

            <Field label="FF&amp;E per Unit" id="c-ffe"
              tip="Furniture, fixtures & equipment for BTR projects.\n\nTypical: $3,000–$8,000 per unit."
              helper="Typical: $3K–$8K per unit"
            >
              <DollarInput id="c-ffe" value={costs.ffe_per_unit}
                onChange={(v) => updateConfig(`${base}.ffe_per_unit`, v)} step={500} />
            </Field>

            <Field label="OpEx Ratio" id="c-opex"
              tip="Annual operating expenses as % of effective gross income.\n\nIncludes: mgmt (8–10%), maintenance (5–8%), insurance (2–3%), taxes.\n\nTypical: 35–45%."
              helper="Typical: 35–45% of EGI"
            >
              <PercentInput id="c-opex" value={costs.opex_ratio}
                onChange={(v) => updateConfig(`${base}.opex_ratio`, v)} max={0.70} />
            </Field>

            <Field label="Exit Cap Rate" id="c-cap"
              tip="Cap rate applied to Year 1 stabilized NOI to determine exit value.\n\nClass A apartments: 4–5.5%; Class B: 5–6.5%."
              helper="Typical: 4.5–6.0% • Applied to Year 1 NOI at exit"
              error={capRateErr}
            >
              <PercentInput id="c-cap" value={costs.exit_cap_rate}
                onChange={(v) => updateConfig(`${base}.exit_cap_rate`, v)} min={0.005} max={0.15} />
            </Field>

            <Field label="Disposition Cost" id="c-disp"
              tip="Selling costs at disposition as % of gross proceeds.\n\nIncludes: broker commission, transfer tax, legal, title.\n\nTypical: 1.0–2.5%."
              helper="Typical: 1.0–2.5% • Broker + transfer costs"
            >
              <PercentInput id="c-disp" value={costs.disposition_cost_pct}
                onChange={(v) => updateConfig(`${base}.disposition_cost_pct`, v)} max={0.05} />
            </Field>
          </div>
        </section>
      )}

      {/* Cost Summary */}
      <div className="rounded-xl border p-4" style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}>
        <p className="mb-3 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Estimated Cost Summary
        </p>
        <div className="grid grid-cols-3 gap-x-8 gap-y-2">
          <CRow label="Total GFA"          value={`${Math.round(summary.gfa).toLocaleString()} SF`} />
          <CRow label="Total Hard Costs"   value={fmtM(summary.hardTotal)} />
          <CRow label="Total Soft Costs"   value={fmtM(summary.softTotal)} />
          <CRow label="Total Project Cost" value={fmtM(summary.total)} navy />
          <CRow label="Cost per Unit"      value={fmtM(summary.costPerUnit)} />
          <CRow label="Cost per GFA SF"    value={`$${Math.round(summary.costPerSf)}/SF`} />
        </div>
        <p className="mt-2 text-xs" style={{ color: '#9CA3AF' }}>* Estimate — full calculation runs in Excel engine</p>
      </div>

    </div>
  );
}

function CRow({ label, value, navy }: { label: string; value: string; navy?: boolean }) {
  return (
    <div className="flex items-baseline justify-between gap-2">
      <span className="text-xs" style={{ color: '#6B7280' }}>{label}</span>
      <span className="font-mono text-sm font-semibold" style={{ color: navy ? '#1F4981' : '#1A1A2E' }}>{value}</span>
    </div>
  );
}
