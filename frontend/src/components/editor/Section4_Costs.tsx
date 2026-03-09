/**
 * Section4_Costs — Step 4: Development Costs
 *
 * Sections:
 *   1. Land & Hard Costs
 *   2. Soft Costs & Fees
 *   3. Per-Unit & Government Fees
 *   4. Carry Costs (during construction)
 *   5. BTR exit assumptions (BTR only)
 *
 * Read-only summary panel: Total Hard, Soft, Project Cost, Cost/Unit, Cost/SF
 */
import { useMemo, useState } from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { PercentInput, NumberInput, DollarInput } from '../ui';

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
  children:    React.ReactNode;
  className?:  string;
}

function Field({ label, id, required, tooltip, helperText, children, className }: FieldProps) {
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
      {helperText && (
        <p className="text-xs" style={{ color: '#9CA3AF' }}>{helperText}</p>
      )}
    </div>
  );
}

// ── Section header ────────────────────────────────────────────────────────

function SectionHeader({ children }: { children: React.ReactNode }) {
  return (
    <h2 className="mb-4 text-sm font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
      {children}
    </h2>
  );
}

// ── Format helpers ────────────────────────────────────────────────────────

function fmtM(n: number): string {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000)     return `$${Math.round(n / 1_000).toLocaleString()}K`;
  return `$${Math.round(n).toLocaleString()}`;
}

function fmtNum(n: number, prefix = '', suffix = ''): string {
  return `${prefix}${n.toLocaleString('en-US', { maximumFractionDigits: 0 })}${suffix}`;
}

// ── Tooltips ──────────────────────────────────────────────────────────────

const TOOLTIPS = {
  land: `Total land acquisition cost including purchase price, broker commissions, and due-diligence costs.\n\nAs % of total cost: 10–20% is typical. Land > 25% of total costs is a warning sign for yield.`,
  hard: `Direct construction cost per gross floor area (GFA) SF.\n\nTypical ranges:\n  • Wood-frame (4–6 stories): $180–$280/SF\n  • Mid-rise concrete (8–12 stories): $250–$400/SF\n  • High-rise (>12 stories): $350–$550/SF\n\nIncludes: structural, MEP, finishes, site work.`,
  contingency: `Buffer for unexpected cost overruns on hard costs.\n\nTypical: 3–5% with an established GC, 7–10% for complex projects or early-stage estimates.\n\nThis is added on top of your hard cost estimate, not included in it.`,
  efficiency: `Net sellable/rentable SF as a % of total gross floor area (GFA).\n\nThe remaining % covers corridors, lobbies, mechanical rooms, and stairs.\n\nTypical: 82–88% for residential towers; 75–82% for podium buildings.`,
  soft: `Architecture, engineering, permits, legal fees, and project management, expressed as a % of hard costs.\n\nTypical: 8–12% for well-planned projects; up to 15% in high-permit-cost jurisdictions like NYC or SF.`,
  dev_fee: `Sponsor/developer management fee as a % of total project cost.\n\nTypical: 3–5%. This is the sponsor's compensation for managing the development process, not their equity profit.`,
  commission: `Real estate brokerage commission paid to selling agents as a % of gross revenue.\n\nTypical: 2–4% for new construction condo sales. BTR dispositions may be 1–2%.`,
  marketing: `Total marketing and sales centre budget including model suites, advertising, website, and events.\n\nTypical: $3,000–$8,000 per unit for a mid-market condo project.`,
  closing_costs: `Buyer-side closing costs paid by the developer as a concession (if applicable), or transfer/title costs borne by the seller.\n\nTypical: 1–2% of gross revenue.`,
  warranty: `Post-closing warranty reserve per unit. Covers deficiencies and workmanship claims for 1–2 years.\n\nTypical: $1,500–$3,000 per unit in the US.`,
  impact_fees: `Municipal development impact fees charged by local government per dwelling unit.\n\nHighly variable: $2,000–$5,000 in low-cost Sun Belt markets; $15,000–$30,000 in California/Northeast.`,
  transfer_tax: `State and/or county transfer tax on sale proceeds. Auto-populated based on selected state.\n\nExamples: Texas 0%, Florida ~0.4%, New York ~1.4%. Can be significant in high-tax states.`,
  prop_tax: `Annual property tax on the land during the construction period.\n\nThis is assessed on the land value (pre-improvement) and will increase after project completion. Confirm rate with your local assessor or tax advisor.`,
  insurance: `Builder's risk insurance annual premium covering the property under construction.\n\nTypical: $800–$1,200 per unit per year, or ~0.1–0.15% of hard costs.`,
  inflation: `Annual inflation rate applied to hard costs over the construction period.\n\nTypical: 2–5%. This models cost escalation risk on materials and labour. Use 3% as a base case.`,
  ffe: `Furniture, Fixtures & Equipment per unit for BTR (build-to-rent) projects.\n\nTypical: $3,000–$8,000 per unit for a mid-market BTR product. Only applies if units are delivered furnished.`,
  opex: `Annual operating expenses (excluding debt service) as a % of effective gross income (EGI).\n\nIncludes: property management (8–10%), maintenance (5–8%), insurance (2–3%), taxes (varies), utilities (common areas).\n\nTypical: 35–45% for stabilized multifamily.`,
  exit_cap: `The capitalization rate applied to Year 1 stabilized NOI to determine the exit/disposition value.\n\nLower cap rate = higher valuation. Use market comp data from recent comparable sales.\n\nTypical Class A apartments: 4–5.5%; Class B: 5–6.5%.`,
  disposition: `Total selling costs at disposition as a % of gross sale proceeds.\n\nIncludes: broker commission (0.75–1.5%), transfer tax, legal fees, and title insurance.\n\nTypical: 1.0–2.5%.`,
};

// ── Main component ─────────────────────────────────────────────────────────

export function Section4_Costs() {
  const { config, updateConfig } = useProjectStore();
  const costs   = config.phases[0].costs;
  const unitMix = config.phases[0].unit_mix;
  const isBtr   = config.asset_type === 'btr';
  const base    = 'phases.0.costs';

  const totalUnits  = unitMix.reduce((s, u) => s + u.count, 0);
  const totalNetSF  = unitMix.reduce((s, u) => s + u.count * u.avg_sf, 0);

  // ── Calculated cost summary ──────────────────────────────────────────
  const summary = useMemo(() => {
    const gfa         = costs.efficiency_ratio > 0 ? totalNetSF / costs.efficiency_ratio : 0;
    const hardBase    = gfa * costs.hard_cost_per_sf;
    const hardTotal   = hardBase * (1 + costs.hard_cost_contingency_pct);
    const softTotal   = hardTotal * costs.soft_cost_pct;
    const grossRev    = unitMix.reduce((s, u) => s + u.count * u.avg_sf * u.base_price_per_sf, 0);
    const commissions = grossRev * (costs.sales_commission_pct + costs.closing_costs_pct + costs.transfer_tax_pct);
    const perUnitFixed = (costs.impact_fees_per_unit + costs.builder_warranty_per_unit) * totalUnits;
    const carryTotal  = costs.property_tax_annual + costs.insurance_annual; // annual; engine prorates
    const subTotal    = costs.land_cost + hardTotal + softTotal + costs.marketing_total + perUnitFixed + carryTotal;
    const devFee      = subTotal * costs.developer_fee_pct;
    const totalCost   = subTotal + devFee + commissions;
    const costPerUnit = totalUnits > 0 ? totalCost / totalUnits : 0;
    const costPerSf   = gfa > 0 ? totalCost / gfa : 0;
    return { gfa, hardTotal, softTotal, totalCost, costPerUnit, costPerSf };
  }, [costs, unitMix, totalNetSF, totalUnits]);

  return (
    <div className="space-y-6">

      {/* ── 1. Land & Hard Costs ──────────────────────────────────── */}
      <div>
        <SectionHeader>Land &amp; Hard Costs</SectionHeader>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field
            label="Land Cost"
            id="c-land"
            required
            tooltip={TOOLTIPS.land}
            helperText={`Total acquisition cost • Typical: $${Math.round(80000 * totalUnits / 1000)}K–$${Math.round(200000 * totalUnits / 1000)}K for ${totalUnits} units`}
          >
            <DollarInput
              id="c-land"
              value={costs.land_cost}
              onChange={(v) => updateConfig(`${base}.land_cost`, v)}
            />
          </Field>

          <Field
            label="Hard Cost per SF"
            id="c-hard"
            required
            tooltip={TOOLTIPS.hard}
            helperText="Typical: $180–$280 (wood-frame), $250–$400 (concrete) • Per gross SF"
          >
            <NumberInput
              id="c-hard"
              value={costs.hard_cost_per_sf}
              onChange={(v) => updateConfig(`${base}.hard_cost_per_sf`, v)}
              min={50} max={1000} step={5} prefix="$" suffix="/SF"
            />
          </Field>

          <Field
            label="Hard Cost Contingency"
            id="c-cont"
            tooltip={TOOLTIPS.contingency}
            helperText="Typical: 3–7% • Added on top of your hard cost estimate"
          >
            <PercentInput
              id="c-cont"
              value={costs.hard_cost_contingency_pct}
              onChange={(v) => updateConfig(`${base}.hard_cost_contingency_pct`, v)}
              max={0.25}
            />
          </Field>

          <Field
            label="Efficiency Ratio"
            id="c-eff"
            required
            tooltip={TOOLTIPS.efficiency}
            helperText={`Net SF ÷ GFA • Currently: ${totalNetSF.toLocaleString()} net SF ÷ ${Math.round(summary.gfa).toLocaleString()} GFA`}
          >
            <PercentInput
              id="c-eff"
              value={costs.efficiency_ratio}
              onChange={(v) => updateConfig(`${base}.efficiency_ratio`, v)}
              min={0.50} max={0.95}
            />
          </Field>
        </div>
      </div>

      {/* ── 2. Soft Costs & Fees ──────────────────────────────────── */}
      <div>
        <SectionHeader>Soft Costs &amp; Fees</SectionHeader>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field
            label="Soft Cost %"
            id="c-soft"
            tooltip={TOOLTIPS.soft}
            helperText="Typical: 8–15% • % of hard costs: arch, eng, permits, legal"
          >
            <PercentInput
              id="c-soft"
              value={costs.soft_cost_pct}
              onChange={(v) => updateConfig(`${base}.soft_cost_pct`, v)}
              max={0.30}
            />
          </Field>

          <Field
            label="Developer Fee"
            id="c-dev"
            tooltip={TOOLTIPS.dev_fee}
            helperText="Typical: 3–5% • % of total project cost (exc. commissions)"
          >
            <PercentInput
              id="c-dev"
              value={costs.developer_fee_pct}
              onChange={(v) => updateConfig(`${base}.developer_fee_pct`, v)}
              max={0.10}
            />
          </Field>

          <Field
            label="Sales Commission"
            id="c-comm"
            tooltip={TOOLTIPS.commission}
            helperText="Typical: 2–4% • % of gross sale revenue"
          >
            <PercentInput
              id="c-comm"
              value={costs.sales_commission_pct}
              onChange={(v) => updateConfig(`${base}.sales_commission_pct`, v)}
              max={0.10}
            />
          </Field>

          <Field
            label="Marketing Budget"
            id="c-mkt"
            tooltip={TOOLTIPS.marketing}
            helperText={`Typical: ${fmtNum(3000 * totalUnits)}–${fmtNum(8000 * totalUnits)} for ${totalUnits} units • Sales centre + advertising`}
          >
            <DollarInput
              id="c-mkt"
              value={costs.marketing_total}
              onChange={(v) => updateConfig(`${base}.marketing_total`, v)}
            />
          </Field>
        </div>
      </div>

      {/* ── 3. Per-Unit & Government Fees ────────────────────────── */}
      <div>
        <SectionHeader>Per-Unit &amp; Government Fees</SectionHeader>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field
            label="Closing Costs"
            id="c-close"
            tooltip={TOOLTIPS.closing_costs}
            helperText="Typical: 1–2% • % of gross sale revenue"
          >
            <PercentInput
              id="c-close"
              value={costs.closing_costs_pct}
              onChange={(v) => updateConfig(`${base}.closing_costs_pct`, v)}
              max={0.05}
            />
          </Field>

          <Field
            label="Builder Warranty"
            id="c-warranty"
            tooltip={TOOLTIPS.warranty}
            helperText="Typical: $1,500–$3,000 per unit • Post-closing deficiency reserve"
          >
            <DollarInput
              id="c-warranty"
              value={costs.builder_warranty_per_unit}
              onChange={(v) => updateConfig(`${base}.builder_warranty_per_unit`, v)}
              step={100}
            />
          </Field>

          <Field
            label="Impact Fees"
            id="c-impact"
            tooltip={TOOLTIPS.impact_fees}
            helperText={`Typical: $2K–$30K/unit • Currently: ${fmtM(costs.impact_fees_per_unit * totalUnits)} total for ${totalUnits} units`}
          >
            <DollarInput
              id="c-impact"
              value={costs.impact_fees_per_unit}
              onChange={(v) => updateConfig(`${base}.impact_fees_per_unit`, v)}
              step={500}
            />
          </Field>

          <Field
            label="Transfer Tax"
            id="c-transfer"
            tooltip={TOOLTIPS.transfer_tax}
            helperText="Auto-set by state in Section 1 • Varies: 0% (TX) to 1.4%+ (NY)"
          >
            <PercentInput
              id="c-transfer"
              value={costs.transfer_tax_pct}
              onChange={(v) => updateConfig(`${base}.transfer_tax_pct`, v)}
              max={0.05}
            />
          </Field>
        </div>
      </div>

      {/* ── 4. Carry Costs ───────────────────────────────────────── */}
      <div>
        <SectionHeader>Carry Costs (During Construction)</SectionHeader>
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">

          <Field
            label="Property Tax (Annual)"
            id="c-ptax"
            tooltip={TOOLTIPS.prop_tax}
            helperText="Annual tax on land value during construction • Confirm with local assessor"
          >
            <DollarInput
              id="c-ptax"
              value={costs.property_tax_annual}
              onChange={(v) => updateConfig(`${base}.property_tax_annual`, v)}
            />
          </Field>

          <Field
            label="Insurance (Annual)"
            id="c-ins"
            tooltip={TOOLTIPS.insurance}
            helperText={`Builder's risk insurance • Typical: ${fmtM(800 * totalUnits)}–${fmtM(1200 * totalUnits)}/yr for ${totalUnits} units`}
          >
            <DollarInput
              id="c-ins"
              value={costs.insurance_annual}
              onChange={(v) => updateConfig(`${base}.insurance_annual`, v)}
            />
          </Field>

          <Field
            label="Cost Inflation Rate"
            id="c-infl"
            tooltip={TOOLTIPS.inflation}
            helperText="Typical: 2–5% • Annual escalation applied to hard costs over construction"
          >
            <PercentInput
              id="c-infl"
              value={costs.inflation_rate}
              onChange={(v) => updateConfig(`${base}.inflation_rate`, v)}
              max={0.15}
            />
          </Field>
        </div>
      </div>

      {/* ── 5. BTR Exit Assumptions ──────────────────────────────── */}
      {isBtr && (
        <div>
          <SectionHeader>BTR Operating &amp; Exit Assumptions</SectionHeader>
          <div className="grid grid-cols-2 gap-x-6 gap-y-5">

            <Field
              label="FF&amp;E per Unit"
              id="c-ffe"
              tooltip={TOOLTIPS.ffe}
              helperText="Typical: $3K–$8K per unit • Furnishings for BTR product"
            >
              <DollarInput
                id="c-ffe"
                value={costs.ffe_per_unit}
                onChange={(v) => updateConfig(`${base}.ffe_per_unit`, v)}
                step={500}
              />
            </Field>

            <Field
              label="OpEx Ratio"
              id="c-opex"
              tooltip={TOOLTIPS.opex}
              helperText="Typical: 35–45% of EGI • Management, maintenance, insurance, taxes"
            >
              <PercentInput
                id="c-opex"
                value={costs.opex_ratio}
                onChange={(v) => updateConfig(`${base}.opex_ratio`, v)}
                max={0.70}
              />
            </Field>

            <Field
              label="Exit Cap Rate"
              id="c-cap"
              tooltip={TOOLTIPS.exit_cap}
              helperText="Typical: 4.5–6.0% • Applied to Year 1 stabilized NOI at disposition"
            >
              <PercentInput
                id="c-cap"
                value={costs.exit_cap_rate}
                onChange={(v) => updateConfig(`${base}.exit_cap_rate`, v)}
                max={0.15}
              />
            </Field>

            <Field
              label="Disposition Cost"
              id="c-disp"
              tooltip={TOOLTIPS.disposition}
              helperText="Typical: 1.0–2.5% • Broker commission + transfer costs at sale"
            >
              <PercentInput
                id="c-disp"
                value={costs.disposition_cost_pct}
                onChange={(v) => updateConfig(`${base}.disposition_cost_pct`, v)}
                max={0.05}
              />
            </Field>
          </div>
        </div>
      )}

      {/* ── Cost Summary Panel ───────────────────────────────────── */}
      <div className="rounded-xl border p-4" style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}>
        <p className="mb-3 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Estimated Cost Summary
        </p>
        <div className="grid grid-cols-2 gap-x-8 gap-y-2 sm:grid-cols-3">
          <CostRow label="Total GFA"          value={`${Math.round(summary.gfa).toLocaleString()} SF`} />
          <CostRow label="Total Hard Costs"   value={fmtM(summary.hardTotal)} />
          <CostRow label="Total Soft Costs"   value={fmtM(summary.softTotal)} />
          <CostRow label="Total Project Cost" value={fmtM(summary.totalCost)} highlight />
          <CostRow label="Cost per Unit"      value={fmtM(summary.costPerUnit)} />
          <CostRow label="Cost per GFA SF"    value={`$${Math.round(summary.costPerSf)}/SF`} />
        </div>
        <p className="mt-2 text-xs" style={{ color: '#9CA3AF' }}>
          * Estimate only — full calculation runs in the Excel engine
        </p>
      </div>

    </div>
  );
}

// ── CostRow ───────────────────────────────────────────────────────────────

function CostRow({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <div className="flex items-baseline justify-between gap-2">
      <span className="text-xs" style={{ color: '#6B7280' }}>{label}</span>
      <span
        className="font-mono text-sm font-semibold"
        style={{ color: highlight ? '#1F4981' : '#1A1A2E' }}
      >
        {value}
      </span>
    </div>
  );
}
