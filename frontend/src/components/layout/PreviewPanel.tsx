/**
 * PreviewPanel — right-side sticky panel showing live metrics from /api/preview.
 * Updated by the usePreview hook (debounced 800ms) via previewStore.
 *
 * Includes a synthetic J-curve sparkline built from aggregate metrics.
 * (Exact monthly cash flows live in the Excel file; this is an approximation
 * using a smooth S-curve for the draw-down and recovery phases.)
 */
import {
  AreaChart, Area, ReferenceLine,
  ResponsiveContainer, Tooltip,
} from 'recharts';
import { usePreviewStore, fmtIrr, fmtEm, fmtPct, fmtK } from '../../store/previewStore';
import { ReadOnlyMetric } from '../ui/ReadOnlyMetric';
import type { MetricVariant } from '../ui/ReadOnlyMetric';
import type { PreviewMetrics } from '../../types/project';

// ── Variant helpers ───────────────────────────────────────────────────────

function irrVariant(irr: number | null | undefined): MetricVariant {
  if (irr == null || !isFinite(irr)) return 'default';
  if (irr >= 0.20) return 'positive';
  if (irr >= 0.12) return 'warning';
  return 'negative';
}

function marginVariant(margin: number | null | undefined): MetricVariant {
  if (margin == null || !isFinite(margin)) return 'default';
  if (margin >= 0.20) return 'positive';
  if (margin >= 0.10) return 'warning';
  return 'negative';
}

// ── J-curve data synthesis ────────────────────────────────────────────────
// Builds a synthetic cumulative LP cash flow curve from aggregate metrics.
// Shape: equity drawn down over ~60% of hold, then recovered + profit over last 40%.

interface CurvePoint { t: number; v: number }

function sCurve(x: number): number {
  // Smooth step: 0 → 1 as x goes 0 → 1
  return x * x * (3 - 2 * x);
}

function makeJCurve(metrics: PreviewMetrics): CurvePoint[] {
  const n      = Math.max(metrics.n_months, 6);
  const eq     = metrics.total_equity_required;
  const total  = eq + metrics.net_profit;   // cumulative final return

  // Construction draw-down: ~60% of hold period
  const drawEnd = Math.round(n * 0.60);

  return Array.from({ length: n + 1 }, (_, t) => {
    let v: number;
    if (t <= drawEnd) {
      v = -eq * sCurve(t / drawEnd);
    } else {
      const progress = (t - drawEnd) / (n - drawEnd);
      v = -eq + total * sCurve(progress);
    }
    return { t, v: Math.round(v / 1000) }; // $K
  });
}

// ── Custom tooltip ────────────────────────────────────────────────────────

function JCurveTooltip({
  active, payload,
}: { active?: boolean; payload?: { value: number }[] }) {
  if (!active || !payload?.length) return null;
  const val = payload[0].value;
  return (
    <div
      className="rounded px-2 py-1 text-xs shadow"
      style={{ backgroundColor: '#1A1A2E', color: '#E5E7EB' }}
    >
      {val >= 0 ? '+' : ''}{val.toLocaleString('en-US')}K
    </div>
  );
}

// ── Component ─────────────────────────────────────────────────────────────

export function PreviewPanel() {
  const { metrics, isLoading, error } = usePreviewStore();
  const curveData    = metrics ? makeJCurve(metrics) : null;
  const curvePositive = curveData
    ? (curveData[curveData.length - 1]?.v ?? 0) > 0
    : false;

  return (
    <aside
      className="sticky top-4 flex h-fit flex-col gap-0 overflow-hidden rounded-xl border"
      style={{ borderColor: '#E5E7EB', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.07)' }}
    >
      {/* ── Header ──────────────────────────────────────────────── */}
      <div
        className="flex items-center justify-between px-4 py-3"
        style={{ backgroundColor: '#1F4981' }}
      >
        <span className="text-sm font-semibold text-white">Live Preview</span>
        {isLoading && (
          <span className="flex items-center gap-1.5 text-xs" style={{ color: '#93C5FD' }}>
            <span
              className="inline-block h-2 w-2 animate-pulse rounded-full"
              style={{ backgroundColor: '#93C5FD' }}
            />
            Calculating…
          </span>
        )}
      </div>

      {/* ── Error ───────────────────────────────────────────────── */}
      {error && !isLoading && (
        <div className="px-4 py-3" style={{ backgroundColor: '#FEF2F2' }}>
          <p className="text-xs font-medium" style={{ color: '#B91C1C' }}>
            Preview unavailable
          </p>
          <p className="mt-0.5 text-xs" style={{ color: '#9CA3AF' }}>
            Backend not reachable — metrics shown when server is running.
          </p>
        </div>
      )}

      {/* ── Metrics ─────────────────────────────────────────────── */}
      {metrics ? (
        <div className="divide-y bg-white" style={{ borderColor: '#F3F4F6' }}>

          {/* Returns */}
          <div className="grid grid-cols-2 gap-x-4 gap-y-3 px-4 py-4">
            <ReadOnlyMetric
              label="Levered IRR"
              value={fmtIrr(metrics.levered_irr)}
              variant={irrVariant(metrics.levered_irr)}
              large
            />
            <ReadOnlyMetric
              label="Unlevered IRR"
              value={fmtIrr(metrics.unlevered_irr)}
              variant={irrVariant(metrics.unlevered_irr)}
            />
            <ReadOnlyMetric
              label="LP IRR"
              value={fmtIrr(metrics.lp_irr)}
              variant={irrVariant(metrics.lp_irr)}
            />
            <ReadOnlyMetric
              label="LP Equity Mult"
              value={fmtEm(metrics.lp_em)}
              variant={metrics.lp_em >= 1.5 ? 'positive' : metrics.lp_em >= 1.0 ? 'warning' : 'negative'}
            />
          </div>

          {/* J-curve sparkline */}
          {curveData && (
            <div className="px-4 py-3">
              <p
                className="mb-1.5 text-xs font-medium uppercase tracking-wide"
                style={{ color: '#9CA3AF' }}
              >
                LP J-Curve (synthetic)
              </p>
              <ResponsiveContainer width="100%" height={64}>
                <AreaChart data={curveData} margin={{ top: 4, right: 0, bottom: 4, left: 0 }}>
                  <defs>
                    <linearGradient id="jcurve-pos" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#16A34A" stopOpacity={0.25} />
                      <stop offset="95%" stopColor="#16A34A" stopOpacity={0.02} />
                    </linearGradient>
                    <linearGradient id="jcurve-neg" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#1F4981" stopOpacity={0.15} />
                      <stop offset="95%" stopColor="#1F4981" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <ReferenceLine y={0} stroke="#E5E7EB" strokeWidth={1} />
                  <Tooltip
                    content={<JCurveTooltip />}
                    cursor={{ stroke: '#E5E7EB', strokeWidth: 1 }}
                  />
                  <Area
                    type="monotone"
                    dataKey="v"
                    stroke={curvePositive ? '#16A34A' : '#1F4981'}
                    strokeWidth={1.5}
                    fill={curvePositive ? 'url(#jcurve-pos)' : 'url(#jcurve-neg)'}
                    dot={false}
                    activeDot={{ r: 3, fill: '#1F4981' }}
                  />
                </AreaChart>
              </ResponsiveContainer>
              <p className="mt-1 text-center text-xs" style={{ color: '#9CA3AF' }}>
                Approximate shape — exact values in Excel
              </p>
            </div>
          )}

          {/* Profit */}
          <div className="grid grid-cols-2 gap-x-4 gap-y-3 px-4 py-4">
            <ReadOnlyMetric
              label="Net Profit"
              value={fmtK(metrics.net_profit)}
              variant={marginVariant(metrics.profit_margin)}
            />
            <ReadOnlyMetric
              label="Profit Margin"
              value={fmtPct(metrics.profit_margin)}
              variant={marginVariant(metrics.profit_margin)}
            />
            <ReadOnlyMetric
              label="Total Revenue"
              value={fmtK(metrics.total_gross_revenue)}
            />
            <ReadOnlyMetric
              label="Total Costs"
              value={fmtK(metrics.total_costs)}
            />
          </div>

          {/* Capital */}
          <div className="grid grid-cols-2 gap-x-4 gap-y-3 px-4 py-4">
            <ReadOnlyMetric
              label="Equity Required"
              value={fmtK(metrics.total_equity_required)}
            />
            <ReadOnlyMetric
              label="Peak Debt"
              value={fmtK(metrics.peak_debt)}
            />
            <ReadOnlyMetric
              label="Total Units"
              value={String(metrics.total_units)}
            />
            <ReadOnlyMetric
              label="Hold Period"
              value={`${metrics.n_months} mo`}
            />
          </div>
        </div>
      ) : !isLoading ? (
        <div className="flex flex-col items-center justify-center bg-white px-4 py-8">
          <div
            className="mb-3 flex h-10 w-10 items-center justify-center rounded-full"
            style={{ backgroundColor: '#EEF2F9' }}
          >
            <span style={{ color: '#1F4981', fontSize: '18px' }}>◎</span>
          </div>
          <p className="text-center text-xs font-medium" style={{ color: '#374151' }}>
            Metrics appear here
          </p>
          <p className="mt-1 text-center text-xs" style={{ color: '#9CA3AF' }}>
            as you configure the project
          </p>
        </div>
      ) : null}

      {/* Loading skeleton */}
      {isLoading && !metrics && (
        <div className="flex flex-col gap-3 bg-white px-4 py-4">
          {Array.from({ length: 7 }).map((_, i) => (
            <div
              key={i}
              className="h-7 animate-pulse rounded"
              style={{ backgroundColor: '#F3F4F6', width: i % 2 === 0 ? '100%' : '70%' }}
            />
          ))}
        </div>
      )}

      {/* Footer */}
      <div
        className="border-t px-4 py-2"
        style={{ backgroundColor: '#F9FAFB', borderColor: '#E5E7EB' }}
      >
        <p className="text-center text-xs" style={{ color: '#9CA3AF' }}>
          Updates 0.8s after last change
        </p>
      </div>
    </aside>
  );
}
