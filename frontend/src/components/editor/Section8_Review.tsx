/**
 * Section8_Review — Step 8: Review & Generate
 *
 * Shows:
 *   1. Pre-generate checklist (all must pass before download)
 *   2. Full input summary by section
 *   3. Financial preview metrics
 *   4. Excel tabs list by role
 *   5. Generate button (only active if checklist passes)
 */
import { useNavigate, useParams } from 'react-router-dom';
import { useProjectStore }          from '../../store/projectStore';
import { usePreviewStore, fmtIrr, fmtEm, fmtK, fmtPct } from '../../store/previewStore';
import { useGenerate }              from '../../hooks/usePreview';
import { Badge }                    from '../ui/Badge';
import { ROLE_INFO, SENSITIVITY_VARIABLE_LABELS, SENSITIVITY_METRIC_LABELS } from '../../types/defaults';

// ── Pre-generate check types ──────────────────────────────────────────────

interface Check {
  id:      string;
  label:   string;
  section: number;
  pass:    boolean;
  detail?: string;
}

function runChecks(config: ReturnType<typeof useProjectStore.getState>['config']): Check[] {
  const phase   = config.phases[0];
  const unitMix = phase.unit_mix;
  const costs   = phase.costs;
  const timing  = phase.timing;
  const wf      = config.waterfall;

  const totalUnits    = unitMix.reduce((s, u) => s + u.count, 0);
  const depositSum    = phase.deposit_structure.reduce((s, d) => s + d.pct_of_price, 0);
  const lpGpSum       = Math.round((wf.lp_equity_pct + wf.gp_equity_pct) * 10000) / 10000;
  const tiersOk       = wf.tiers.every(t => Math.round((t.lp_split + t.gp_split) * 10000) / 10000 === 1);
  const datesOk       = timing.sales_start_date > timing.land_close_date;
  const hasRevenue    = unitMix.some(u =>
    (config.asset_type === 'btr' ? u.base_rent_per_mo > 0 : u.base_price_per_sf > 0)
  );

  return [
    {
      id:      'required_fields',
      label:   'All required fields are filled',
      section: 1,
      pass:    Boolean(config.project_name?.trim()),
      detail:  !config.project_name?.trim() ? 'Project name is required' : undefined,
    },
    {
      id:      'total_units',
      label:   'Total units > 0',
      section: 2,
      pass:    totalUnits > 0,
      detail:  totalUnits === 0 ? 'Add at least one unit type in Section 2' : undefined,
    },
    {
      id:      'revenue_source',
      label:   'At least one revenue source configured',
      section: 2,
      pass:    hasRevenue,
      detail:  !hasRevenue ? `Set ${config.asset_type === 'btr' ? 'rent per month' : 'price per SF'} for at least one unit type` : undefined,
    },
    {
      id:      'construction_duration',
      label:   'Construction duration > 0',
      section: 3,
      pass:    timing.construction_duration_mo > 0,
      detail:  timing.construction_duration_mo === 0 ? 'Construction duration must be at least 1 month' : undefined,
    },
    {
      id:      'dates_in_order',
      label:   'Model timeline is internally consistent',
      section: 3,
      pass:    datesOk,
      detail:  !datesOk ? 'Sales start date must be after land close date' : undefined,
    },
    {
      id:      'deposit_pct',
      label:   'Deposit percentages ≤ 50% total',
      section: 2,
      pass:    config.asset_type === 'btr' || depositSum <= 0.50,
      detail:  depositSum > 0.50 ? `Current total: ${(depositSum * 100).toFixed(1)}% — reduce deposit percentages` : undefined,
    },
    {
      id:      'lp_gp_sum',
      label:   'LP% + GP% = 100%',
      section: 6,
      pass:    lpGpSum === 1.0,
      detail:  lpGpSum !== 1.0 ? `Current total: ${(lpGpSum * 100).toFixed(1)}% — adjust capital split` : undefined,
    },
    {
      id:      'tiers_sum',
      label:   'All waterfall tiers: LP% + GP% = 100%',
      section: 6,
      pass:    tiersOk,
      detail:  !tiersOk ? 'Check each tier: LP split + GP split must equal 100%' : undefined,
    },
    {
      id:      'land_cost',
      label:   'Land cost entered',
      section: 4,
      pass:    costs.land_cost > 0,
      detail:  costs.land_cost === 0 ? 'Enter the land cost in Section 4' : undefined,
    },
  ];
}

// ── Component ─────────────────────────────────────────────────────────────

export function Section8_Review() {
  const navigate = useNavigate();
  const { projectId = 'new' } = useParams<{ projectId: string }>();
  const config  = useProjectStore((s) => s.config);
  const metrics = usePreviewStore((s) => s.metrics);
  const { generate, isGenerating, generateError, generateSuccess } = useGenerate();

  const phase      = config.phases[0];
  const totalUnits = phase.unit_mix.reduce((s, u) => s + u.count, 0);
  const roleInfo   = ROLE_INFO[config.user_role];
  const checks     = runChecks(config);
  const allPass    = checks.every((c) => c.pass);

  function goTo(section: number) {
    navigate(`/editor/${projectId}/section/${section}`);
  }

  return (
    <div className="flex flex-col gap-6">

      {/* ── Pre-generate checklist ──────────────────────────────── */}
      <div className="rounded-xl border bg-white p-5" style={{ borderColor: '#E5E7EB' }}>
        <h3 className="mb-1 text-sm font-semibold" style={{ color: '#1A1A2E' }}>Pre-Generate Checklist</h3>
        <p className="mb-4 text-xs" style={{ color: '#9CA3AF' }}>
          All checks must pass before you can download the model.
        </p>
        <div className="flex flex-col gap-2">
          {checks.map((check) => (
            <div key={check.id} className="flex items-start gap-3">
              <span className="mt-0.5 flex-shrink-0 text-sm font-bold" style={{ color: check.pass ? '#16A34A' : '#DC2626' }}>
                {check.pass ? '✓' : '✗'}
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-sm" style={{ color: check.pass ? '#374151' : '#DC2626' }}>
                  {check.label}
                </p>
                {!check.pass && check.detail && (
                  <p className="mt-0.5 text-xs" style={{ color: '#DC2626' }}>
                    {check.detail}
                    {' '}
                    <button
                      onClick={() => goTo(check.section)}
                      className="font-medium underline"
                      style={{ color: '#1F4981' }}
                    >
                      Fix in Section {check.section} →
                    </button>
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* ── Input summary ────────────────────────────────────────── */}
      <div className="rounded-xl border bg-white p-5" style={{ borderColor: '#E5E7EB' }}>
        <h3 className="mb-4 text-sm font-semibold" style={{ color: '#1A1A2E' }}>Configuration Summary</h3>

        <div className="grid grid-cols-2 gap-6">
          {/* Section 1: Project Info */}
          <SummarySection title="Project Info" onEdit={() => goTo(1)}>
            <Row label="Name"       value={config.project_name || '—'} />
            <Row label="Location"   value={`${config.city || '—'}, ${config.state || '—'}`} />
            <Row label="Asset Type" value={config.asset_type.replace('_', '-').toUpperCase()} />
            <Row label="Role"       value={roleInfo?.label ?? config.user_role} />
            <Row label="Units"      value={config.display_units === 'thousands' ? '$000s' : '$MM'} />
          </SummarySection>

          {/* Section 2: Unit Mix */}
          <SummarySection title="Unit Mix" onEdit={() => goTo(2)}>
            <Row label="Total Units"   value={`${totalUnits} units`} />
            <Row label="Unit Types"    value={`${phase.unit_mix.length} types`} />
            {config.asset_type !== 'btr' && (
              <Row label="Deposit Tiers" value={`${phase.deposit_structure.length} deposits`} />
            )}
          </SummarySection>

          {/* Section 3: Timing */}
          <SummarySection title="Timing" onEdit={() => goTo(3)}>
            <Row label="Land Close"   value={fmtDateStr(phase.timing.land_close_date)} />
            <Row label="Sales Start"  value={fmtDateStr(phase.timing.sales_start_date)} />
            <Row label="Construction" value={`${phase.timing.construction_duration_mo} months`} />
            <Row label="Draw Curve"   value={phase.timing.draw_curve_type.replace('_', ' ')} />
            {config.asset_type === 'btr' && (
              <Row label="Hold Period" value={`${phase.timing.hold_period_years} years`} />
            )}
          </SummarySection>

          {/* Section 4: Costs */}
          <SummarySection title="Costs" onEdit={() => goTo(4)}>
            <Row label="Land Cost"     value={fmtK(phase.costs.land_cost)} />
            <Row label="Hard Cost/SF"  value={`$${phase.costs.hard_cost_per_sf}/SF`} />
            <Row label="Soft Cost"     value={`${(phase.costs.soft_cost_pct * 100).toFixed(0)}% of hard`} />
            <Row label="Developer Fee" value={`${(phase.costs.developer_fee_pct * 100).toFixed(0)}%`} />
            <Row label="Commission"    value={`${(phase.costs.sales_commission_pct * 100).toFixed(0)}%`} />
          </SummarySection>

          {/* Section 5: Financing */}
          <SummarySection title="Financing" onEdit={() => goTo(5)}>
            <Row label="Land Loan"   value={phase.financing.land_loan.enabled
              ? `${(phase.financing.land_loan.ltv * 100).toFixed(0)}% LTV @ ${(phase.financing.land_loan.rate * 100).toFixed(1)}%`
              : 'Disabled'} />
            <Row label="Const. Loan" value={phase.financing.construction_loan.enabled
              ? `${(phase.financing.construction_loan.ltc * 100).toFixed(0)}% LTC @ ${(phase.financing.construction_loan.rate * 100).toFixed(1)}%`
              : 'Disabled'} />
            <Row label="Mezz"        value={phase.financing.mezz.enabled
              ? `${fmtK(phase.financing.mezz.amount)} @ ${(phase.financing.mezz.rate * 100).toFixed(0)}%`
              : 'Disabled'} />
          </SummarySection>

          {/* Section 6: Waterfall */}
          <SummarySection title="Waterfall" onEdit={() => goTo(6)}>
            <Row label="LP / GP"    value={`${(config.waterfall.lp_equity_pct * 100).toFixed(0)}% / ${(config.waterfall.gp_equity_pct * 100).toFixed(0)}%`} />
            <Row label="Pref Return" value={`${(config.waterfall.preferred_return_rate * 100).toFixed(0)}% ${config.waterfall.preferred_return_compounding}`} />
            <Row label="Tiers"      value={`${config.waterfall.tiers.length} promote tiers`} />
          </SummarySection>

          {/* Section 7: Sensitivity */}
          <SummarySection title="Sensitivity" onEdit={() => goTo(7)}>
            <Row label="X-Axis"  value={SENSITIVITY_VARIABLE_LABELS[config.sensitivity.x_variable]} />
            <Row label="Y-Axis"  value={SENSITIVITY_VARIABLE_LABELS[config.sensitivity.y_variable]} />
            <Row label="Output"  value={SENSITIVITY_METRIC_LABELS[config.sensitivity.output_metric]} />
          </SummarySection>
        </div>
      </div>

      {/* ── Financial preview ─────────────────────────────────────── */}
      {metrics && (
        <div className="rounded-xl border bg-white p-5" style={{ borderColor: '#E5E7EB' }}>
          <h3 className="mb-4 text-sm font-semibold" style={{ color: '#1A1A2E' }}>Financial Preview</h3>
          <div className="grid grid-cols-3 gap-3">
            <MetricBox label="Levered IRR"   value={fmtIrr(metrics.levered_irr)}   good={metrics.levered_irr >= 0.15} />
            <MetricBox label="Unlevered IRR" value={fmtIrr(metrics.unlevered_irr)} good={metrics.unlevered_irr >= 0.12} />
            <MetricBox label="LP IRR"        value={fmtIrr(metrics.lp_irr)}        good={metrics.lp_irr >= 0.12} />
            <MetricBox label="LP EM"         value={fmtEm(metrics.lp_em)}          good={metrics.lp_em >= 1.5} />
            <MetricBox label="Net Profit"    value={fmtK(metrics.net_profit)}      good={metrics.net_profit > 0} />
            <MetricBox label="Profit Margin" value={fmtPct(metrics.profit_margin)} good={metrics.profit_margin >= 0.15} />
          </div>
        </div>
      )}

      {/* ── Excel tabs ───────────────────────────────────────────── */}
      <div className="rounded-xl border bg-white p-5" style={{ borderColor: '#E5E7EB' }}>
        <h3 className="mb-3 text-sm font-semibold" style={{ color: '#1A1A2E' }}>Excel Tabs to be Generated</h3>
        <p className="mb-3 text-xs" style={{ color: '#9CA3AF' }}>
          Based on role: <strong>{roleInfo?.label}</strong>
        </p>
        <div className="flex flex-wrap gap-2">
          {(roleInfo?.tabs ?? 'Cover · Dashboard').split('·').map((tab) => tab.trim()).filter(Boolean).map((tab) => (
            <Badge key={tab} variant="navy">{tab}</Badge>
          ))}
        </div>
      </div>

      {/* ── Generate button ──────────────────────────────────────── */}
      <div className="rounded-xl border p-5" style={{ borderColor: '#E5E7EB', backgroundColor: '#EEF2F9' }}>
        <h3 className="mb-1 text-sm font-semibold" style={{ color: '#1F4981' }}>Generate Excel Model</h3>
        <p className="mb-4 text-xs" style={{ color: '#6B7280' }}>
          Downloads a professionally formatted, formula-driven .xlsx file tailored to your role.
          Generation typically takes 5–15 seconds.
        </p>

        {!allPass && (
          <div className="mb-3 rounded-lg px-3 py-2 text-sm" style={{ backgroundColor: '#FEF9C3', color: '#92400E' }}>
            Please fix the failed checks above before generating.
          </div>
        )}

        {generateSuccess && (
          <div className="mb-3 rounded-lg px-3 py-2 text-sm" style={{ backgroundColor: '#DCFCE7', color: '#15803D' }}>
            Your Excel model has been generated and downloaded successfully.
          </div>
        )}

        {generateError && (
          <div className="mb-3 rounded-lg px-3 py-2 text-sm" style={{ backgroundColor: '#FEE2E2', color: '#B91C1C' }}>
            {generateError}
          </div>
        )}

        <button
          onClick={generate}
          disabled={isGenerating || !allPass}
          className="flex w-full items-center justify-center gap-2 rounded-lg px-4 py-3 text-sm font-semibold text-white transition-colors disabled:opacity-60"
          style={{ backgroundColor: isGenerating || !allPass ? '#6B7280' : '#1F4981' }}
        >
          {isGenerating ? (
            <>
              <span className="animate-spin">⟳</span>
              Generating Model...
            </>
          ) : (
            `Download Excel Model (.xlsx)`
          )}
        </button>

        {allPass && (
          <p className="mt-2 text-center text-xs" style={{ color: '#9CA3AF' }}>
            All {checks.length} checks passed — ready to generate
          </p>
        )}
      </div>

    </div>
  );
}

// ── Helper sub-components ─────────────────────────────────────────────────

function SummarySection({
  title, onEdit, children,
}: { title: string; onEdit: () => void; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <h4 className="text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>{title}</h4>
        <button onClick={onEdit} className="text-xs hover:underline" style={{ color: '#1F4981' }}>
          Edit →
        </button>
      </div>
      <div className="flex flex-col gap-1.5">{children}</div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-baseline justify-between gap-2">
      <span className="text-xs" style={{ color: '#9CA3AF' }}>{label}</span>
      <span className="font-mono text-xs font-medium" style={{ color: '#1A1A2E' }}>{value}</span>
    </div>
  );
}

function MetricBox({ label, value, good }: { label: string; value: string; good: boolean }) {
  return (
    <div className="rounded-lg p-3 text-center" style={{ backgroundColor: '#F8F9FA' }}>
      <p className="text-xs" style={{ color: '#9CA3AF' }}>{label}</p>
      <p className="mt-1 font-mono text-lg font-bold" style={{ color: good ? '#16A34A' : '#DC2626' }}>
        {value}
      </p>
    </div>
  );
}

function fmtDateStr(dateStr: string): string {
  const [y, m] = dateStr.split('-').map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
}
