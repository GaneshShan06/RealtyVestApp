/**
 * ReviewGenerate — Step 8: Review & Generate
 *
 * Layout:
 *   Left column (2/3): read-only summary of all inputs, grouped by section.
 *                       Each section is collapsible with an "Edit" link.
 *   Right column (1/3): pre-generate checklist, live preview metrics,
 *                        role selector, Generate button.
 *
 * Generate flow:
 *   1. User clicks Generate → full-screen loading overlay
 *   2. POST /api/generate → triggers file download
 *   3. Success banner or error with details
 */
import { useState }                     from 'react';
import { useNavigate, useParams }        from 'react-router-dom';
import { useProjectStore }               from '../../store/projectStore';
import { usePreviewStore, fmtIrr, fmtEm, fmtK, fmtPct } from '../../store/previewStore';
import { useGenerate }                   from '../../hooks/usePreview';
import { Badge }                         from '../ui/Badge';
import { Select }                        from '../ui';
import type { UserRole }                 from '../../types/project';
import {
  ROLE_INFO,
  SENSITIVITY_VARIABLE_LABELS,
  SENSITIVITY_METRIC_LABELS,
} from '../../types/defaults';

// ── Types ─────────────────────────────────────────────────────────────────

interface Check {
  id:      string;
  label:   string;
  section: number;
  pass:    boolean;
  detail?: string;
}

interface Warning {
  id:      string;
  message: string;
  section: number;
}

// ── Checks ────────────────────────────────────────────────────────────────

function runChecks(
  config: ReturnType<typeof useProjectStore.getState>['config'],
): Check[] {
  const phase    = config.phases[0];
  const unitMix  = phase.unit_mix;
  const costs    = phase.costs;
  const timing   = phase.timing;
  const wf       = config.waterfall;

  const totalUnits = unitMix.reduce((s, u) => s + u.count, 0);
  const depositSum = phase.deposit_structure.reduce((s, d) => s + d.pct_of_price, 0);
  const lpGpSum    = Math.round((wf.lp_equity_pct + wf.gp_equity_pct) * 10000) / 10000;
  const tiersOk    = wf.tiers.every(
    (t) => Math.round((t.lp_split + t.gp_split) * 10000) / 10000 === 1,
  );
  const datesOk    = timing.sales_start_date >= timing.land_close_date;
  const hasRevenue = unitMix.some((u) =>
    config.asset_type === 'btr' ? u.base_rent_per_mo > 0 : u.base_price_per_sf > 0,
  );

  const cl = phase.financing.construction_loan;
  const tiersAscOk = (() => {
    for (let i = 0; i < wf.tiers.length - 1; i++) {
      const curr = wf.tiers[i].irr_hurdle ?? 0;
      const next = wf.tiers[i + 1].irr_hurdle ?? 0;
      if (i + 1 < wf.tiers.length - 1 && next > 0 && next <= curr) return false;
    }
    return true;
  })();
  const sensRangeOk = (() => {
    const xOk = config.sensitivity.x_range.every((v, i, a) => i === 0 || v > a[i - 1]);
    const yOk = config.sensitivity.y_range.every((v, i, a) => i === 0 || v > a[i - 1]);
    return xOk && yOk;
  })();

  return [
    {
      id:      'required_fields',
      label:   'Project name filled',
      section: 1,
      pass:    Boolean(config.project_name?.trim()),
      detail:  !config.project_name?.trim() ? 'Enter a project name in Section 1' : undefined,
    },
    {
      id:      'total_units',
      label:   'Total units > 0',
      section: 2,
      pass:    totalUnits > 0,
      detail:  totalUnits === 0 ? 'Add at least one unit type with count > 0' : undefined,
    },
    {
      id:      'revenue_source',
      label:   'At least one revenue source configured',
      section: 2,
      pass:    hasRevenue,
      detail:  !hasRevenue
        ? `Set ${config.asset_type === 'btr' ? 'rent per month' : 'price per SF'} > 0`
        : undefined,
    },
    {
      id:      'construction_duration',
      label:   'Construction duration > 0',
      section: 3,
      pass:    timing.construction_duration_mo > 0,
      detail:  timing.construction_duration_mo === 0
        ? 'Enter construction duration in Section 3'
        : undefined,
    },
    {
      id:      'dates_in_order',
      label:   'Model timeline is internally consistent',
      section: 3,
      pass:    datesOk,
      detail:  !datesOk ? 'Sales start date must be on or after land close date' : undefined,
    },
    {
      id:      'deposit_pct',
      label:   'Total deposit ≤ 50% of price',
      section: 2,
      pass:    config.asset_type === 'btr' || depositSum <= 0.50,
      detail:  depositSum > 0.50
        ? `Current total: ${(depositSum * 100).toFixed(1)}% — reduce deposit percentages`
        : undefined,
    },
    {
      id:      'land_cost',
      label:   'Land cost entered',
      section: 4,
      pass:    costs.land_cost > 0,
      detail:  costs.land_cost === 0 ? 'Enter the land cost in Section 4' : undefined,
    },
    {
      id:      'lp_gp_sum',
      label:   'LP% + GP% = 100%',
      section: 6,
      pass:    lpGpSum === 1.0,
      detail:  lpGpSum !== 1.0
        ? `Current total: ${(lpGpSum * 100).toFixed(1)}% — adjust capital split`
        : undefined,
    },
    {
      id:      'tiers_sum',
      label:   'All waterfall tiers: LP% + GP% = 100%',
      section: 6,
      pass:    tiersOk,
      detail:  !tiersOk ? 'Check each tier — LP split + GP split must equal 100%' : undefined,
    },
    {
      id:      'const_loan_rate',
      label:   'Construction loan rate > 0',
      section: 5,
      pass:    !cl.enabled || cl.rate > 0,
      detail:  cl.enabled && cl.rate === 0 ? 'Enter a construction loan rate in Section 5' : undefined,
    },
    {
      id:      'exit_cap_rate',
      label:   'Exit cap rate > 0 (BTR)',
      section: 4,
      pass:    config.asset_type !== 'btr' || costs.exit_cap_rate > 0,
      detail:  config.asset_type === 'btr' && costs.exit_cap_rate === 0 ? 'Enter an exit cap rate in Section 4' : undefined,
    },
    {
      id:      'tier_hurdles_asc',
      label:   'Waterfall tier hurdles in ascending order',
      section: 6,
      pass:    tiersAscOk,
      detail:  !tiersAscOk ? 'Tier IRR hurdles must increase from Tier 1 to last — fix in Section 6' : undefined,
    },
    {
      id:      'sens_range_unique',
      label:   'Sensitivity axis values strictly ascending',
      section: 7,
      pass:    sensRangeOk,
      detail:  !sensRangeOk ? 'X and Y axis values must be strictly ascending with no duplicates' : undefined,
    },
  ];
}

// ── Financial sanity warnings ─────────────────────────────────────────────

function runWarnings(
  config: ReturnType<typeof useProjectStore.getState>['config'],
  metrics: ReturnType<typeof usePreviewStore.getState>['metrics'],
): Warning[] {
  const warnings: Warning[] = [];
  const phase  = config.phases[0];
  const costs  = phase.costs;
  const cl     = phase.financing.construction_loan;
  const wf     = config.waterfall;

  // LTC > 80%
  if (cl.enabled && cl.ltc > 0.80)
    warnings.push({ id: 'ltc_high', section: 5,
      message: `Construction loan LTC of ${(cl.ltc * 100).toFixed(0)}% exceeds 80% — most lenders cap at 75–80%` });

  // Hard cost out of range
  if (costs.hard_cost_per_sf < 120 || costs.hard_cost_per_sf > 500)
    warnings.push({ id: 'hard_cost_range', section: 4,
      message: `Hard cost of $${costs.hard_cost_per_sf}/SF is outside the typical $120–$500/SF range` });

  // Developer fee > 6%
  if (costs.developer_fee_pct > 0.06)
    warnings.push({ id: 'dev_fee_high', section: 4,
      message: `Developer fee of ${(costs.developer_fee_pct * 100).toFixed(1)}% exceeds 6% — typical: 3–5%` });

  // Preferred return > 12%
  if (wf.preferred_return_rate > 0.12)
    warnings.push({ id: 'pref_return_high', section: 6,
      message: `Preferred return of ${(wf.preferred_return_rate * 100).toFixed(0)}% exceeds 12% — typical institutional deals use 6–10%` });

  // Land cost > 30% of total cost (approximate)
  const unitMix = phase.unit_mix;
  const netSF   = unitMix.reduce((s, u) => s + u.count * u.avg_sf, 0);
  const gfa     = costs.efficiency_ratio > 0 ? netSF / costs.efficiency_ratio : 0;
  const hard    = gfa * costs.hard_cost_per_sf * (1 + costs.hard_cost_contingency_pct);
  const soft    = hard * costs.soft_cost_pct;
  const units   = unitMix.reduce((s, u) => s + u.count, 0);
  const perUnit = (costs.impact_fees_per_unit + costs.builder_warranty_per_unit) * units;
  const carry   = costs.property_tax_annual + costs.insurance_annual;
  const sub     = costs.land_cost + hard + soft + costs.marketing_total + perUnit + carry;
  const total   = sub + sub * costs.developer_fee_pct;
  if (costs.land_cost > 0 && total > 0 && costs.land_cost / total > 0.30)
    warnings.push({ id: 'land_pct_high', section: 4,
      message: `Land cost is ${(costs.land_cost / total * 100).toFixed(0)}% of total project cost — above 30% may compress development yield` });

  // IRR < 0%
  if (metrics && isFinite(metrics.levered_irr) && metrics.levered_irr < 0)
    warnings.push({ id: 'irr_negative', section: 4,
      message: `Levered IRR is ${(metrics.levered_irr * 100).toFixed(1)}% — current inputs destroy value at the equity level` });

  // Any metric is NaN or Infinity
  if (metrics) {
    const metricPairs: [string, number | null | undefined][] = [
      ['Unlevered IRR', metrics.unlevered_irr],
      ['Levered IRR',   metrics.levered_irr],
      ['LP IRR',        metrics.lp_irr],
      ['LP Equity Multiple', metrics.lp_em],
      ['Net Profit',    metrics.net_profit],
      ['Profit Margin', metrics.profit_margin],
    ];
    const badMetric = metricPairs.find(([, v]) => v != null && !isFinite(v));
    if (badMetric)
      warnings.push({ id: 'nan_metric', section: 1,
        message: `${badMetric[0]} produced an invalid result (NaN/Infinity) — check for zero or conflicting inputs` });
  }

  return warnings;
}

// ── Helpers ───────────────────────────────────────────────────────────────

function fmtDate(dateStr: string): string {
  const [y, m] = dateStr.split('-').map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
}

const ROLE_OPTIONS = Object.entries(ROLE_INFO).map(([v, info]) => ({
  value: v as UserRole,
  label: info.label,
}));

// ── Component ─────────────────────────────────────────────────────────────

export function ReviewGenerate() {
  const navigate = useNavigate();
  const { projectId = 'new' } = useParams<{ projectId: string }>();

  const { config, updateConfig } = useProjectStore();
  const metrics  = usePreviewStore((s) => s.metrics);
  const { generate, isGenerating, generateError, generateSuccess, clearGenerateError } = useGenerate();

  const phase        = config.phases[0];
  const roleInfo     = ROLE_INFO[config.user_role];
  const checks       = runChecks(config);
  const allPass      = checks.every((c) => c.pass);
  const failCount    = checks.filter((c) => !c.pass).length;
  const warnings     = runWarnings(config, metrics);
  const warnCount    = warnings.length;

  // Which summary sections are open
  const [openSections, setOpenSections] = useState<Set<number>>(
    () => new Set([1, 2, 3, 4, 5, 6, 7]),
  );

  function toggleSection(n: number) {
    setOpenSections((prev) => {
      const next = new Set(prev);
      if (next.has(n)) { next.delete(n); } else { next.add(n); }
      return next;
    });
  }

  function goTo(section: number) {
    navigate(`/editor/${projectId}/section/${section}`);
  }

  const totalUnits = phase.unit_mix.reduce((s, u) => s + u.count, 0);

  return (
    <>
      {/* ── Loading overlay ─────────────────────────────────────────── */}
      {isGenerating && (
        <div
          className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-4"
          style={{ backgroundColor: 'rgba(26, 26, 46, 0.75)', backdropFilter: 'blur(4px)' }}
        >
          <div
            className="flex flex-col items-center gap-4 rounded-2xl p-8 shadow-2xl"
            style={{ backgroundColor: '#FFFFFF', minWidth: '280px' }}
          >
            <Spinner />
            <p className="text-base font-semibold" style={{ color: '#1A1A2E' }}>
              Building your model…
            </p>
            <p className="text-sm" style={{ color: '#9CA3AF' }}>
              This typically takes 5–15 seconds
            </p>
            <div className="h-1.5 w-full overflow-hidden rounded-full" style={{ backgroundColor: '#E5E7EB' }}>
              <div
                className="h-full rounded-full"
                style={{ width: '60%', backgroundColor: '#1F4981', animation: 'pulse 1.5s ease-in-out infinite' }}
              />
            </div>
          </div>
        </div>
      )}

      {/* ── Main content ─────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">

        {/* ── Left: Collapsible section summaries ─────────────────── */}
        <div className="flex flex-col gap-3 lg:col-span-2">
          <p className="text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
            Configuration Summary
          </p>

          <CollapsibleSection
            num={1} title="Project Setup"
            open={openSections.has(1)}
            onToggle={() => toggleSection(1)}
            onEdit={() => goTo(1)}
          >
            <Row label="Project Name" value={config.project_name || '—'} />
            <Row label="Location"     value={`${config.city || '—'}, ${config.state || '—'}`} />
            <Row label="Asset Type"   value={config.asset_type.replace(/_/g, '-').toUpperCase()} />
            <Row label="Role"         value={roleInfo?.label ?? config.user_role} />
            <Row label="Display"      value={config.display_units === 'thousands' ? '$000s' : '$MM'} />
          </CollapsibleSection>

          <CollapsibleSection
            num={2} title="Unit Mix & Revenue"
            open={openSections.has(2)}
            onToggle={() => toggleSection(2)}
            onEdit={() => goTo(2)}
          >
            <Row label="Total Units" value={`${totalUnits}`} />
            <Row label="Unit Types"  value={`${phase.unit_mix.length}`} />
            {phase.unit_mix.map((u, i) => (
              <Row
                key={i}
                label={u.custom_name || u.type || `Type ${i + 1}`}
                value={
                  config.asset_type === 'btr'
                    ? `${u.count} units @ $${u.base_rent_per_mo.toLocaleString()}/mo`
                    : `${u.count} units @ $${u.base_price_per_sf}/SF · ${u.avg_sf} SF`
                }
              />
            ))}
            {config.asset_type !== 'btr' && phase.deposit_structure.length > 0 && (
              <Row
                label="Deposits"
                value={phase.deposit_structure
                  .map((d) => `${(d.pct_of_price * 100).toFixed(0)}%`)
                  .join(' + ')}
              />
            )}
          </CollapsibleSection>

          <CollapsibleSection
            num={3} title="Project Timing"
            open={openSections.has(3)}
            onToggle={() => toggleSection(3)}
            onEdit={() => goTo(3)}
          >
            <Row label="Land Close"        value={fmtDate(phase.timing.land_close_date)} />
            <Row label="Sales Start"       value={config.asset_type !== 'btr' ? fmtDate(phase.timing.sales_start_date) : '—'} />
            <Row label="Pre-sale Target"   value={config.asset_type !== 'btr' ? `${(phase.timing.presale_pct_required * 100).toFixed(0)}%` : '—'} />
            <Row label="Construction"      value={`${phase.timing.construction_duration_mo} months`} />
            <Row label="Gap to Closing"    value={config.asset_type !== 'btr' ? `${phase.timing.gap_to_closing_mo} months` : '—'} />
            <Row label="Draw Curve"        value={phase.timing.draw_curve_type.replace(/_/g, ' ')} />
            {config.asset_type === 'btr' && (
              <>
                <Row label="Months to Stabilize" value={`${phase.timing.months_to_stabilization} months`} />
                <Row label="Hold Period"          value={`${phase.timing.hold_period_years} years`} />
              </>
            )}
          </CollapsibleSection>

          <CollapsibleSection
            num={4} title="Development Costs"
            open={openSections.has(4)}
            onToggle={() => toggleSection(4)}
            onEdit={() => goTo(4)}
          >
            <Row label="Land Cost"        value={fmtK(phase.costs.land_cost)} />
            <Row label="Hard Cost / SF"   value={`$${phase.costs.hard_cost_per_sf} / SF`} />
            <Row label="Contingency"      value={`${(phase.costs.hard_cost_contingency_pct * 100).toFixed(0)}%`} />
            <Row label="Soft Cost"        value={`${(phase.costs.soft_cost_pct * 100).toFixed(0)}% of hard`} />
            <Row label="Developer Fee"    value={`${(phase.costs.developer_fee_pct * 100).toFixed(0)}%`} />
            <Row label="Sales Commission" value={config.asset_type !== 'btr' ? `${(phase.costs.sales_commission_pct * 100).toFixed(0)}%` : '—'} />
            <Row label="Marketing"        value={fmtK(phase.costs.marketing_total)} />
            {config.asset_type === 'btr' && (
              <>
                <Row label="FF&E / Unit"    value={`$${phase.costs.ffe_per_unit.toLocaleString()}`} />
                <Row label="OpEx Ratio"     value={`${(phase.costs.opex_ratio * 100).toFixed(0)}% of EGI`} />
                <Row label="Exit Cap Rate"  value={`${(phase.costs.exit_cap_rate * 100).toFixed(1)}%`} />
              </>
            )}
          </CollapsibleSection>

          <CollapsibleSection
            num={5} title="Financing"
            open={openSections.has(5)}
            onToggle={() => toggleSection(5)}
            onEdit={() => goTo(5)}
          >
            <Row
              label="Land Loan"
              value={phase.financing.land_loan.enabled
                ? `${(phase.financing.land_loan.ltv * 100).toFixed(0)}% LTV @ ${(phase.financing.land_loan.rate * 100).toFixed(1)}%`
                : 'Disabled'}
            />
            <Row
              label="Construction Loan"
              value={phase.financing.construction_loan.enabled
                ? `${(phase.financing.construction_loan.ltc * 100).toFixed(0)}% LTC @ ${(phase.financing.construction_loan.rate * 100).toFixed(1)}%`
                : 'Disabled'}
            />
            <Row
              label="Mezz / Pref Equity"
              value={phase.financing.mezz.enabled
                ? `${fmtK(phase.financing.mezz.amount)} @ ${(phase.financing.mezz.rate * 100).toFixed(0)}%`
                : 'Disabled'}
            />
            <Row
              label="Permanent Loan"
              value={phase.financing.permanent_loan?.enabled
                ? `${(phase.financing.permanent_loan.ltv * 100).toFixed(0)}% LTV @ ${(phase.financing.permanent_loan.rate * 100).toFixed(1)}%`
                : 'Disabled'}
            />
          </CollapsibleSection>

          <CollapsibleSection
            num={6} title="Equity & Waterfall"
            open={openSections.has(6)}
            onToggle={() => toggleSection(6)}
            onEdit={() => goTo(6)}
          >
            <Row label="LP / GP Split"     value={`${(config.waterfall.lp_equity_pct * 100).toFixed(0)}% / ${(config.waterfall.gp_equity_pct * 100).toFixed(0)}%`} />
            <Row label="Preferred Return"  value={`${(config.waterfall.preferred_return_rate * 100).toFixed(0)}% ${config.waterfall.preferred_return_compounding}`} />
            <Row label="Return of Capital" value={config.waterfall.return_of_capital_first ? 'Yes — ROC first' : 'No'} />
            <Row label="GP Catch-Up"       value={config.waterfall.gp_catchup_enabled ? `${(config.waterfall.gp_catchup_pct * 100).toFixed(0)}%` : 'Disabled'} />
            {config.waterfall.tiers.map((t, i) => (
              <Row
                key={i}
                label={`Tier ${i + 1}${i === config.waterfall.tiers.length - 1 ? ' (Residual)' : ''}`}
                value={
                  i === config.waterfall.tiers.length - 1
                    ? `LP ${(t.lp_split * 100).toFixed(0)}% / GP ${(t.gp_split * 100).toFixed(0)}%`
                    : `IRR > ${t.irr_hurdle ? (t.irr_hurdle * 100).toFixed(0) + '%' : '—'} → LP ${(t.lp_split * 100).toFixed(0)}% / GP ${(t.gp_split * 100).toFixed(0)}%`
                }
              />
            ))}
          </CollapsibleSection>

          <CollapsibleSection
            num={7} title="Sensitivity Analysis"
            open={openSections.has(7)}
            onToggle={() => toggleSection(7)}
            onEdit={() => goTo(7)}
          >
            <Row label="X-Axis Variable" value={SENSITIVITY_VARIABLE_LABELS[config.sensitivity.x_variable]} />
            <Row label="X-Axis Values"   value={config.sensitivity.x_range.map((v) => String(v)).join(', ')} />
            <Row label="Y-Axis Variable" value={SENSITIVITY_VARIABLE_LABELS[config.sensitivity.y_variable]} />
            <Row label="Y-Axis Values"   value={config.sensitivity.y_range.map((v) => String(v)).join(', ')} />
            <Row label="Output Metric"   value={SENSITIVITY_METRIC_LABELS[config.sensitivity.output_metric]} />
          </CollapsibleSection>
        </div>

        {/* ── Right: Checklist + Preview + Role + Generate ─────────── */}
        <div className="flex flex-col gap-4">

          {/* Pre-generate checklist */}
          <div className="rounded-xl border bg-white p-4" style={{ borderColor: '#E5E7EB' }}>
            <div className="mb-3 flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>
                Pre-Generate Checklist
              </h3>
              <div className="flex items-center gap-1.5">
                {warnCount > 0 && (
                  <span className="rounded-full px-2 py-0.5 text-xs font-medium" style={{ backgroundColor: '#FEF9C3', color: '#92400E' }}>
                    {warnCount} warning{warnCount > 1 ? 's' : ''}
                  </span>
                )}
                {allPass
                  ? <span className="rounded-full px-2 py-0.5 text-xs font-medium" style={{ backgroundColor: '#DCFCE7', color: '#15803D' }}>All passed</span>
                  : <span className="rounded-full px-2 py-0.5 text-xs font-medium" style={{ backgroundColor: '#FEE2E2', color: '#B91C1C' }}>{failCount} failed</span>
                }
              </div>
            </div>
            <div className="flex flex-col gap-2">
              {checks.map((check) => (
                <div key={check.id} className="flex items-start gap-2">
                  <span
                    className="mt-0.5 flex-shrink-0 text-sm font-bold"
                    style={{ color: check.pass ? '#16A34A' : '#DC2626' }}
                  >
                    {check.pass ? '✓' : '✗'}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="text-xs" style={{ color: check.pass ? '#374151' : '#DC2626' }}>
                      {check.label}
                    </p>
                    {!check.pass && check.detail && (
                      <p className="mt-0.5 text-xs" style={{ color: '#9CA3AF' }}>
                        {check.detail}{' '}
                        <button
                          onClick={() => goTo(check.section)}
                          className="font-medium underline"
                          style={{ color: '#1F4981' }}
                        >
                          Fix →
                        </button>
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Financial warnings */}
          {warnCount > 0 && (
            <WarningsPanel warnings={warnings} onNavigate={goTo} />
          )}

          {/* Financial preview */}
          {metrics && (
            <div className="rounded-xl border bg-white p-4" style={{ borderColor: '#E5E7EB' }}>
              <h3 className="mb-3 text-sm font-semibold" style={{ color: '#1A1A2E' }}>
                Financial Preview
              </h3>
              <div className="grid grid-cols-2 gap-2">
                <MetricBox label="Levered IRR"    value={fmtIrr(metrics.levered_irr)}    good={metrics.levered_irr >= 0.15} />
                <MetricBox label="LP IRR"         value={fmtIrr(metrics.lp_irr)}         good={metrics.lp_irr >= 0.12} />
                <MetricBox label="LP Equity Mult" value={fmtEm(metrics.lp_em)}           good={metrics.lp_em >= 1.5} />
                <MetricBox label="Profit Margin"  value={fmtPct(metrics.profit_margin)}  good={metrics.profit_margin >= 0.15} />
                <MetricBox label="Net Profit"     value={fmtK(metrics.net_profit)}       good={metrics.net_profit > 0} colSpan />
              </div>
              <p className="mt-2 text-center text-xs" style={{ color: '#9CA3AF' }}>
                Live estimate — exact values computed in Excel
              </p>
            </div>
          )}

          {/* Role selector */}
          <div className="rounded-xl border bg-white p-4" style={{ borderColor: '#E5E7EB' }}>
            <h3 className="mb-1 text-sm font-semibold" style={{ color: '#1A1A2E' }}>
              Download Role
            </h3>
            <p className="mb-3 text-xs" style={{ color: '#9CA3AF' }}>
              Controls which Excel tabs are included.
            </p>
            <Select
              id="rg-role"
              value={config.user_role}
              onChange={(v) => updateConfig('user_role', v as UserRole)}
              options={ROLE_OPTIONS}
            />
            <p className="mt-2 text-xs" style={{ color: '#6B7280' }}>
              {roleInfo?.description}
            </p>
            <div className="mt-3 flex flex-wrap gap-1">
              {(roleInfo?.tabs ?? '').split('·').map((tab) => tab.trim()).filter(Boolean).map((tab) => (
                <Badge key={tab} variant="navy">{tab}</Badge>
              ))}
            </div>
          </div>

          {/* Generate button */}
          <div className="rounded-xl border p-4" style={{ borderColor: '#C7D7EF', backgroundColor: '#EEF2F9' }}>
            <h3 className="mb-1 text-sm font-semibold" style={{ color: '#1F4981' }}>
              Generate Excel Model
            </h3>
            <p className="mb-4 text-xs" style={{ color: '#6B7280' }}>
              Professionally formatted, formula-driven .xlsx — tailored to your role.
            </p>

            {!allPass && (
              <div className="mb-3 rounded-lg px-3 py-2 text-xs" style={{ backgroundColor: '#FEF9C3', color: '#92400E' }}>
                {failCount} check{failCount > 1 ? 's' : ''} failed — please fix before generating.
              </div>
            )}

            {generateSuccess && (
              <div className="mb-3 rounded-lg px-3 py-2 text-xs" style={{ backgroundColor: '#DCFCE7', color: '#15803D' }}>
                ✓ Your model was generated and downloaded successfully.
              </div>
            )}

            {generateError && (
              <GenerateErrorModal
                message={generateError}
                onRetry={() => { clearGenerateError(); generate(); }}
                onDismiss={clearGenerateError}
              />
            )}

            <button
              onClick={generate}
              disabled={isGenerating || !allPass}
              className="flex w-full items-center justify-center gap-2 rounded-lg px-4 py-3 text-sm font-semibold text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50"
              style={{ backgroundColor: '#1F4981' }}
            >
              {isGenerating ? (
                <>
                  <Spinner small />
                  Generating…
                </>
              ) : (
                <>
                  <span>⬇</span>
                  Download Excel Model (.xlsx)
                </>
              )}
            </button>

            {allPass && !isGenerating && (
              <p className="mt-2 text-center text-xs" style={{ color: '#9CA3AF' }}>
                {checks.length}/{checks.length} checks passed — ready to generate
              </p>
            )}
          </div>

        </div>
      </div>
    </>
  );
}

// ── Sub-components ────────────────────────────────────────────────────────

function CollapsibleSection({
  num, title, open, onToggle, onEdit, children,
}: {
  num: number;
  title: string;
  open: boolean;
  onToggle: () => void;
  onEdit: () => void;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border bg-white" style={{ borderColor: '#E5E7EB' }}>
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3">
        <button
          onClick={onToggle}
          className="flex flex-1 items-center gap-2 text-left"
          aria-expanded={open}
        >
          <span
            className="text-xs transition-transform duration-150"
            style={{
              color: '#9CA3AF',
              display: 'inline-block',
              transform: open ? 'rotate(90deg)' : 'rotate(0deg)',
            }}
          >
            ▶
          </span>
          <span className="text-xs font-medium" style={{ color: '#9CA3AF' }}>
            {num}.
          </span>
          <span className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>{title}</span>
        </button>
        <button
          onClick={onEdit}
          className="flex-shrink-0 text-xs hover:underline"
          style={{ color: '#1F4981' }}
        >
          Edit →
        </button>
      </div>

      {/* Body */}
      {open && (
        <div
          className="grid grid-cols-1 gap-1 border-t px-4 pb-4 pt-3 sm:grid-cols-2"
          style={{ borderColor: '#F3F4F6' }}
        >
          {children}
        </div>
      )}
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-baseline justify-between gap-2 py-0.5">
      <span className="min-w-0 text-xs" style={{ color: '#9CA3AF' }}>{label}</span>
      <span
        className="flex-shrink-0 font-mono text-xs font-medium"
        style={{ color: '#1A1A2E', textAlign: 'right', maxWidth: '55%' }}
      >
        {value}
      </span>
    </div>
  );
}

function MetricBox({
  label, value, good, colSpan,
}: { label: string; value: string; good: boolean; colSpan?: boolean }) {
  return (
    <div
      className={`rounded-lg p-2.5 text-center${colSpan ? ' col-span-2' : ''}`}
      style={{ backgroundColor: '#F8F9FA' }}
    >
      <p className="text-xs" style={{ color: '#9CA3AF' }}>{label}</p>
      <p className="mt-0.5 font-mono text-base font-bold" style={{ color: good ? '#16A34A' : '#DC2626' }}>
        {value}
      </p>
    </div>
  );
}

function Spinner({ small }: { small?: boolean }) {
  const size = small ? 'h-4 w-4' : 'h-10 w-10';
  return (
    <svg
      className={`${size} animate-spin`}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden
    >
      <circle
        className="opacity-25"
        cx="12" cy="12" r="10"
        stroke="#1F4981"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="#1F4981"
        d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"
      />
    </svg>
  );
}

// ── Warnings panel ────────────────────────────────────────────────────────

function WarningsPanel({
  warnings,
  onNavigate,
}: {
  warnings: Warning[];
  onNavigate: (section: number) => void;
}) {
  const [open, setOpen] = useState(true);

  return (
    <div
      className="overflow-hidden rounded-xl border"
      style={{ borderColor: '#FCD34D', backgroundColor: '#FFFBEB' }}
    >
      {/* Header */}
      <button
        type="button"
        className="flex w-full items-center justify-between px-4 py-3 text-left"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
      >
        <div className="flex items-center gap-2">
          <span style={{ color: '#B45309' }}>⚠</span>
          <span className="text-sm font-semibold" style={{ color: '#92400E' }}>
            {warnings.length} Financial Warning{warnings.length > 1 ? 's' : ''}
          </span>
        </div>
        <span
          className="text-xs transition-transform"
          style={{ color: '#B45309', display: 'inline-block', transform: open ? 'rotate(90deg)' : 'rotate(0deg)' }}
        >
          ▶
        </span>
      </button>

      {/* Warning list */}
      {open && (
        <div className="border-t px-4 pb-4 pt-3 flex flex-col gap-2.5" style={{ borderColor: '#FCD34D' }}>
          <p className="text-xs" style={{ color: '#92400E' }}>
            These are non-blocking — you can still generate. Review and adjust if needed.
          </p>
          {warnings.map((w) => (
            <div key={w.id} className="flex items-start gap-2">
              <span className="mt-0.5 flex-shrink-0 text-xs" style={{ color: '#F59E0B' }}>⚠</span>
              <div className="min-w-0 flex-1">
                <p className="text-xs" style={{ color: '#92400E' }}>{w.message}</p>
                <button
                  onClick={() => onNavigate(w.section)}
                  className="mt-0.5 text-xs font-medium underline"
                  style={{ color: '#1F4981' }}
                >
                  Review Section {w.section} →
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Generate error modal ───────────────────────────────────────────────────

interface GenerateErrorModalProps {
  message:   string;
  onRetry:   () => void;
  onDismiss: () => void;
}

function GenerateErrorModal({ message, onRetry, onDismiss }: GenerateErrorModalProps) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center px-4"
      style={{ backgroundColor: 'rgba(26, 26, 46, 0.75)', backdropFilter: 'blur(4px)' }}
    >
      <div
        className="flex w-full max-w-md flex-col rounded-2xl bg-white p-8 shadow-2xl"
      >
        {/* Icon + title */}
        <div className="mb-4 flex items-center gap-3">
          <div
            className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-full text-lg font-bold"
            style={{ backgroundColor: '#FEE2E2', color: '#DC2626' }}
          >
            ✗
          </div>
          <h2 className="text-base font-bold" style={{ color: '#1A1A2E' }}>
            Generation Failed
          </h2>
        </div>

        {/* Error message */}
        <p className="mb-2 text-sm leading-relaxed" style={{ color: '#374151' }}>
          {message}
        </p>

        {/* Hint */}
        <p className="mb-6 text-xs" style={{ color: '#9CA3AF' }}>
          Make sure the backend server is running on port 8000, then try again.
          If the problem persists, check your inputs or reset to defaults.
        </p>

        {/* Actions */}
        <button
          onClick={onRetry}
          className="mb-3 w-full rounded-lg px-4 py-2.5 text-sm font-semibold text-white"
          style={{ backgroundColor: '#1F4981' }}
        >
          Try Again
        </button>
        <button
          onClick={onDismiss}
          className="w-full text-center text-sm"
          style={{ color: '#9CA3AF' }}
        >
          Dismiss
        </button>
      </div>
    </div>
  );
}
