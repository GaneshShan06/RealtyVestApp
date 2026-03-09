/**
 * editor/PreviewPanel — self-contained live preview sidebar.
 *
 * Owns its own debounced POST /api/preview call (500ms). Reads results
 * from previewStore (shared with ReviewGenerate's checklist).
 *
 * Metrics displayed (per Step 10.1 spec):
 *   Unlevered IRR · LP IRR · Equity Multiple
 *   Total Project Cost · Net Profit · Profit Margin
 *
 * J-curve sparkline (~200px):
 *   Synthetic cumulative LP cash position built from aggregate metrics.
 *   Negative area → red fill  |  Positive area → green fill
 *   X-axis = months  |  Y-axis = cumulative $K
 */
import { useEffect, useRef, useState } from 'react';
import {
  ComposedChart, Area, XAxis, YAxis,
  ReferenceLine, ResponsiveContainer, Tooltip as RCTooltip,
} from 'recharts';
import { useProjectStore }  from '../../store/projectStore';
import { usePreviewStore }  from '../../store/previewStore';
import { previewModel }     from '../../api/endpoints';
import { toFriendlyError }  from '../../utils/errorUtils';
import type { PreviewMetrics } from '../../types/project';

// ── Internal debounced fetch (500ms) ──────────────────────────────────────

function usePreviewInternal() {
  const config     = useProjectStore((s) => s.config);
  const setMetrics = usePreviewStore((s) => s.setMetrics);
  const setLoading = usePreviewStore((s) => s.setLoading);
  const setError   = usePreviewStore((s) => s.setError);
  const reqId      = useRef(0);

  useEffect(() => {
    const id = ++reqId.current;
    setLoading(true);

    const timer = setTimeout(async () => {
      try {
        const metrics = await previewModel(config);
        if (id === reqId.current) setMetrics(metrics);
      } catch (err) {
        if (id === reqId.current) setError(toFriendlyError(err));
      }
    }, 500);

    return () => clearTimeout(timer);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [config]);
}

// ── Formatters ────────────────────────────────────────────────────────────

/** IRR with 2 decimal places: 0.2861 → "28.61%" */
function fmtIrr2(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return `${(v * 100).toFixed(2)}%`;
}

/** Equity multiple: 3.24 → "3.24x" */
function fmtEm(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return `${v.toFixed(2)}x`;
}

/** Dollar amount in $K: 42_195_000 → "$42,195K" */
function fmtK(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return `$${Math.round(v / 1000).toLocaleString('en-US')}K`;
}

/** Percentage with 1 decimal: 0.478 → "47.8%" */
function fmtPct1(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '—';
  return `${(v * 100).toFixed(1)}%`;
}

/** Y-axis label for J-curve */
function fmtYAxis(v: number): string {
  if (v === 0) return '$0';
  if (Math.abs(v) >= 1000) return `$${(v / 1000).toFixed(0)}m`;
  return `$${v}K`;
}

// ── J-curve synthesis ─────────────────────────────────────────────────────
// Approximates cumulative LP cash position using a smooth S-curve for both
// the equity draw-down (~60% of hold) and the recovery phase (last 40%).

interface JPoint {
  t:   number;  // month
  pos: number;  // max(0, cumulative) in $K — green area
  neg: number;  // min(0, cumulative) in $K — red area
}

function sCurve(x: number): number {
  return x * x * (3 - 2 * x);
}

function makeJCurve(m: PreviewMetrics): JPoint[] {
  const n       = Math.max(m.n_months, 6);
  const eq      = m.total_equity_required;
  const total   = eq + m.net_profit;
  const drawEnd = Math.round(n * 0.60);

  return Array.from({ length: n + 1 }, (_, t) => {
    let v: number;
    if (t <= drawEnd) {
      v = -eq * sCurve(t / drawEnd);
    } else {
      const p = (t - drawEnd) / (n - drawEnd);
      v = -eq + total * sCurve(p);
    }
    const vk = Math.round(v / 1000);
    return { t, pos: Math.max(0, vk), neg: Math.min(0, vk) };
  });
}

// ── Chart tooltip ─────────────────────────────────────────────────────────

function ChartTooltip({
  active, payload, label,
}: { active?: boolean; payload?: { value: number; dataKey: string }[]; label?: number }) {
  if (!active || !payload?.length) return null;
  const posVal = payload.find((p) => p.dataKey === 'pos')?.value ?? 0;
  const negVal = payload.find((p) => p.dataKey === 'neg')?.value ?? 0;
  const total  = posVal + negVal;
  const color  = total >= 0 ? '#16A34A' : '#DC2626';
  return (
    <div
      className="rounded px-2 py-1.5 text-xs shadow-lg"
      style={{ backgroundColor: '#1A1A2E', color: '#E5E7EB' }}
    >
      <p style={{ color: '#9CA3AF' }}>Month {label}</p>
      <p style={{ color, fontWeight: 600 }}>
        {total >= 0 ? '+' : ''}{total.toLocaleString('en-US')}K
      </p>
    </div>
  );
}

// ── Metric cell ───────────────────────────────────────────────────────────

function MetricCell({
  label, value, large, color, errorMsg,
}: {
  label:     string;
  value:     string;
  large?:    boolean;
  color?:    string;
  errorMsg?: string;
}) {
  const [tip, setTip] = useState(false);
  const isDash        = value === '—';

  return (
    <div className="flex flex-col gap-0.5">
      <span
        className="text-xs font-medium uppercase tracking-wide"
        style={{ color: '#9CA3AF' }}
      >
        {label}
      </span>
      <span
        className={`font-mono ${large ? 'text-2xl font-bold' : 'text-lg font-semibold'} relative inline-flex items-center gap-1`}
        style={{ color: isDash ? '#9CA3AF' : (color ?? '#1A1A2E') }}
      >
        {value}
        {isDash && errorMsg && (
          <span className="relative">
            <button
              type="button"
              aria-label="Why is this unavailable?"
              className="ml-0.5 inline-flex h-3.5 w-3.5 items-center justify-center rounded-full text-xs focus:outline-none"
              style={{ backgroundColor: '#E5E7EB', color: '#9CA3AF', fontSize: '9px' }}
              onMouseEnter={() => setTip(true)}
              onMouseLeave={() => setTip(false)}
              onFocus={() => setTip(true)}
              onBlur={() => setTip(false)}
            >
              ?
            </button>
            {tip && (
              <span
                className="absolute left-5 top-0 z-50 w-48 rounded-lg p-2.5 text-xs leading-relaxed shadow-xl"
                style={{ backgroundColor: '#1A1A2E', color: '#E5E7EB', whiteSpace: 'pre-line', minWidth: '180px' }}
              >
                {errorMsg}
                <span
                  className="absolute -left-1 top-2 h-2 w-2 rotate-45"
                  style={{ backgroundColor: '#1A1A2E' }}
                />
              </span>
            )}
          </span>
        )}
      </span>
    </div>
  );
}

// ── Colour helpers for IRR / Margin ───────────────────────────────────────

function irrColor(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '#9CA3AF';
  if (v >= 0.20) return '#16A34A';
  if (v >= 0.12) return '#F59E0B';
  return '#DC2626';
}

function marginColor(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '#9CA3AF';
  if (v >= 0.20) return '#16A34A';
  if (v >= 0.10) return '#F59E0B';
  return '#DC2626';
}

// ── Loading skeleton ──────────────────────────────────────────────────────

function Skeleton() {
  return (
    <div className="flex flex-col gap-0 divide-y bg-white" style={{ borderColor: '#F3F4F6' }}>
      {/* Metrics skeleton */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-5 px-4 py-4">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="flex flex-col gap-1.5">
            <div className="h-2.5 w-16 animate-pulse rounded" style={{ backgroundColor: '#F3F4F6' }} />
            <div
              className={`animate-pulse rounded ${i === 0 ? 'h-7 w-20' : 'h-5 w-16'}`}
              style={{ backgroundColor: '#F3F4F6' }}
            />
          </div>
        ))}
      </div>

      {/* Sparkline skeleton */}
      <div className="px-4 py-3">
        <div className="mb-2 h-2.5 w-28 animate-pulse rounded" style={{ backgroundColor: '#F3F4F6' }} />
        <div className="h-[200px] w-full animate-pulse rounded-lg" style={{ backgroundColor: '#F3F4F6' }} />
      </div>
    </div>
  );
}

// ── Component ─────────────────────────────────────────────────────────────

export function PreviewPanel() {
  // Own the data fetching — 500ms debounce
  usePreviewInternal();

  const { metrics, isLoading, error } = usePreviewStore();
  const jCurve     = metrics ? makeJCurve(metrics) : null;
  const errorLabel = error ?? 'Backend unavailable — start the server on port 8000.';

  return (
    <aside
      className="sticky top-4 flex h-fit flex-col overflow-hidden rounded-xl border"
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
              className="h-2 w-2 animate-pulse rounded-full"
              style={{ backgroundColor: '#93C5FD', display: 'inline-block' }}
            />
            Calculating…
          </span>
        )}
      </div>

      {/* ── Error banner (non-blocking — keeps last good metrics visible) */}
      {error && (
        <div
          className="flex items-start gap-2 border-b px-4 py-2"
          style={{ backgroundColor: '#FEF2F2', borderColor: '#FECACA' }}
        >
          <span style={{ color: '#B91C1C', fontSize: '12px' }}>⚠</span>
          <p className="text-xs leading-relaxed" style={{ color: '#B91C1C' }}>
            {error}
          </p>
        </div>
      )}

      {/* ── Loading skeleton (no previous metrics yet) ─────────── */}
      {isLoading && !metrics && <Skeleton />}

      {/* ── Metrics + J-curve ────────────────────────────────────── */}
      {metrics ? (
        <div className="divide-y bg-white" style={{ borderColor: '#F3F4F6' }}>

          {/* 6 metrics in 2-column grid */}
          <div className="grid grid-cols-2 gap-x-4 gap-y-4 px-4 py-4">
            <MetricCell
              label="Unlevered IRR"
              value={fmtIrr2(metrics.unlevered_irr)}
              color={irrColor(metrics.unlevered_irr)}
              large
              errorMsg={errorLabel}
            />
            <MetricCell
              label="LP IRR"
              value={fmtIrr2(metrics.lp_irr)}
              color={irrColor(metrics.lp_irr)}
              errorMsg={errorLabel}
            />
            <MetricCell
              label="Equity Multiple"
              value={fmtEm(metrics.lp_em)}
              color={metrics.lp_em >= 1.5 ? '#16A34A' : metrics.lp_em >= 1.0 ? '#F59E0B' : '#DC2626'}
              errorMsg={errorLabel}
            />
            <MetricCell
              label="Total Project Cost"
              value={fmtK(metrics.total_costs)}
              errorMsg={errorLabel}
            />
            <MetricCell
              label="Net Profit"
              value={fmtK(metrics.net_profit)}
              color={metrics.net_profit > 0 ? '#16A34A' : '#DC2626'}
              errorMsg={errorLabel}
            />
            <MetricCell
              label="Profit Margin"
              value={fmtPct1(metrics.profit_margin)}
              color={marginColor(metrics.profit_margin)}
              errorMsg={errorLabel}
            />
          </div>

          {/* J-curve sparkline */}
          {jCurve && (
            <div className="px-4 pb-4 pt-3">
              <p
                className="mb-2 text-xs font-medium uppercase tracking-wide"
                style={{ color: '#9CA3AF' }}
              >
                LP J-Curve — Cumulative Cash ($K)
              </p>
              <ResponsiveContainer width="100%" height={200}>
                <ComposedChart
                  data={jCurve}
                  margin={{ top: 4, right: 8, bottom: 0, left: 4 }}
                >
                  <defs>
                    <linearGradient id="grad-green" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%"   stopColor="#16A34A" stopOpacity={0.35} />
                      <stop offset="100%" stopColor="#16A34A" stopOpacity={0.05} />
                    </linearGradient>
                    <linearGradient id="grad-red" x1="0" y1="1" x2="0" y2="0">
                      <stop offset="0%"   stopColor="#DC2626" stopOpacity={0.35} />
                      <stop offset="100%" stopColor="#DC2626" stopOpacity={0.05} />
                    </linearGradient>
                  </defs>

                  <XAxis
                    dataKey="t"
                    type="number"
                    domain={[0, metrics.n_months]}
                    ticks={[0, Math.round(metrics.n_months / 2), metrics.n_months]}
                    tickFormatter={(v) => `${v}m`}
                    tick={{ fontSize: 9, fill: '#9CA3AF' }}
                    axisLine={{ stroke: '#E5E7EB' }}
                    tickLine={false}
                  />
                  <YAxis
                    tickFormatter={fmtYAxis}
                    tick={{ fontSize: 9, fill: '#9CA3AF' }}
                    axisLine={false}
                    tickLine={false}
                    width={44}
                    tickCount={5}
                  />
                  <ReferenceLine
                    y={0}
                    stroke="#9CA3AF"
                    strokeWidth={1}
                    strokeDasharray="3 3"
                  />
                  <RCTooltip
                    content={<ChartTooltip />}
                    cursor={{ stroke: '#E5E7EB', strokeWidth: 1 }}
                  />

                  {/* Red fill — negative (below zero) */}
                  <Area
                    type="monotone"
                    dataKey="neg"
                    stroke="#DC2626"
                    strokeWidth={1.5}
                    fill="url(#grad-red)"
                    baseValue={0}
                    dot={false}
                    activeDot={{ r: 3, fill: '#DC2626' }}
                    isAnimationActive={false}
                  />

                  {/* Green fill — positive (above zero) */}
                  <Area
                    type="monotone"
                    dataKey="pos"
                    stroke="#16A34A"
                    strokeWidth={1.5}
                    fill="url(#grad-green)"
                    baseValue={0}
                    dot={false}
                    activeDot={{ r: 3, fill: '#16A34A' }}
                    isAnimationActive={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
              <p className="mt-1 text-center text-xs" style={{ color: '#9CA3AF' }}>
                Synthetic shape — exact values in the Excel model
              </p>
            </div>
          )}
        </div>
      ) : !isLoading ? (
        /* Empty state — backend not yet called */
        <div className="flex flex-col items-center justify-center bg-white px-4 py-10">
          <div
            className="mb-3 flex h-12 w-12 items-center justify-center rounded-full"
            style={{ backgroundColor: '#EEF2F9' }}
          >
            <span style={{ color: '#1F4981', fontSize: '22px' }}>◎</span>
          </div>
          <p className="text-center text-xs font-medium" style={{ color: '#374151' }}>
            Metrics appear here
          </p>
          <p className="mt-1 text-center text-xs" style={{ color: '#9CA3AF' }}>
            as you configure the project
          </p>
        </div>
      ) : null}

      {/* ── Footer ──────────────────────────────────────────────── */}
      <div
        className="border-t px-4 py-2"
        style={{ backgroundColor: '#F9FAFB', borderColor: '#E5E7EB' }}
      >
        <p className="text-center text-xs" style={{ color: '#9CA3AF' }}>
          Updates 0.5s after last change
        </p>
      </div>
    </aside>
  );
}
