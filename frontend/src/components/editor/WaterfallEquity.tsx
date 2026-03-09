/**
 * WaterfallEquity — Step 6: Equity & Waterfall
 *
 * Fields (per UI_DEFAULTS_VALIDATION.md §6):
 *   LP Equity % · GP Equity % · Return of Capital First
 *   Preferred Return · Compounding · GP Catch-Up · Catch-Up %
 *   Waterfall Tiers (max 3): IRR Hurdle · EM Hurdle · LP Split · GP Split
 */
import { useState }              from 'react';
import { useProjectStore }       from '../../store/projectStore';
import { usePreviewStore, fmtK } from '../../store/previewStore';
import { PercentInput, NumberInput, Select, Toggle } from '../ui';
import type { PrefCompounding, WaterfallTier } from '../../types/project';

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

function F({ label, id, tip, helper, error, warning, children, className }: {
  label: string; id: string; tip?: string; helper?: string;
  error?: string; warning?: string; children: React.ReactNode; className?: string;
}) {
  return (
    <div className={`flex flex-col gap-1 ${className ?? ''}`}>
      <div className="flex items-center">
        <label htmlFor={id} className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
          {label}
        </label>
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

function Card({ title, description, action, children }: {
  title: string; description?: string; action?: React.ReactNode; children?: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border bg-white p-4" style={{ borderColor: '#E5E7EB' }}>
      <div className="mb-4 flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>{title}</p>
          {description && <p className="text-xs mt-0.5" style={{ color: '#9CA3AF' }}>{description}</p>}
        </div>
        {action}
      </div>
      {children}
    </div>
  );
}

// ── Constants ─────────────────────────────────────────────────────────────

const COMP_OPTIONS: { value: PrefCompounding; label: string }[] = [
  { value: 'annual',  label: 'Annual' },
  { value: 'monthly', label: 'Monthly' },
];

function emptyTier(): WaterfallTier {
  return { irr_hurdle: 0.20, em_hurdle: null, lp_split: 0.70, gp_split: 0.30 };
}

// ── Component ─────────────────────────────────────────────────────────────

export function WaterfallEquity() {
  const { config, updateConfig } = useProjectStore();
  const metrics = usePreviewStore((s) => s.metrics);
  const wf   = config.waterfall;
  const base = 'waterfall';

  function addTier() {
    updateConfig(`${base}.tiers`, [...wf.tiers, emptyTier()]);
  }
  function removeTier(i: number) {
    updateConfig(`${base}.tiers`, wf.tiers.filter((_, j) => j !== i));
  }

  const totalEq = metrics?.total_equity_required ?? null;
  const lpEq    = totalEq != null ? totalEq * wf.lp_equity_pct : null;
  const gpEq    = totalEq != null ? totalEq * wf.gp_equity_pct : null;

  const prefWarn = wf.preferred_return_rate > 0.12
    ? 'Above 12% is unusually high — typical institutional deals use 6–10%' : undefined;

  const tierOrderErr: Record<number, string> = {};
  for (let i = 0; i < wf.tiers.length - 1; i++) {
    const curr = wf.tiers[i].irr_hurdle ?? 0;
    const next = wf.tiers[i + 1].irr_hurdle ?? 0;
    if (i + 1 < wf.tiers.length - 1 && next > 0 && next <= curr) {
      tierOrderErr[i + 1] = `Must exceed Tier ${i + 1} hurdle (${(curr * 100).toFixed(0)}%)`;
    }
  }

  return (
    <div className="flex flex-col gap-4">

      {/* Equity summary from live preview */}
      {totalEq != null && (
        <div className="grid grid-cols-3 gap-3 rounded-xl border p-3" style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}>
          <EqItem label="Total Equity Required" value={fmtK(totalEq)} navy />
          <EqItem label={`LP Equity (${(wf.lp_equity_pct * 100).toFixed(0)}%)`} value={fmtK(lpEq!)} />
          <EqItem label={`GP Equity (${(wf.gp_equity_pct * 100).toFixed(0)}%)`} value={fmtK(gpEq!)} />
        </div>
      )}

      {/* 1. Capital Split */}
      <Card title="Capital Split" description="LP and GP equity contributions as % of total required equity.">
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">
          <F label="LP Equity %" id="wf-lp"
            tip="Limited Partner's share of total equity.\n\nTypical: 85–95%. Higher LP% = less GP skin in the game."
            helper="Typical: 85–95% • Institutional investors"
          >
            <PercentInput id="wf-lp" value={wf.lp_equity_pct}
              onChange={(v) => {
                updateConfig(`${base}.lp_equity_pct`, v);
                updateConfig(`${base}.gp_equity_pct`, Math.round((1 - v) * 10000) / 10000);
              }}
              max={0.99}
            />
          </F>

          <F label="GP Equity %" id="wf-gp"
            tip="General Partner / Sponsor co-investment.\n\nAuto-calculated as 100% − LP%. Represents sponsor's 'skin in the game'.\n\nTypical: 5–15%."
            helper="Auto-calculated as 100% − LP%"
          >
            <PercentInput id="wf-gp" value={wf.gp_equity_pct}
              onChange={(v) => {
                updateConfig(`${base}.gp_equity_pct`, v);
                updateConfig(`${base}.lp_equity_pct`, Math.round((1 - v) * 10000) / 10000);
              }}
              max={0.50}
            />
          </F>
        </div>
      </Card>

      {/* 2. Preferred Return */}
      <Card title="Preferred Return" description="Priority annual return to LP before GP profit share.">
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">
          <F label="Preferred Return" id="wf-pref"
            tip="Annual preferred return on invested equity.\n\nLP receives this before any promote/carry is shared with the GP.\n\nTypical: 6–10%. 8% is the most common market rate."
            helper="Typical: 6–10% • LP priority return"
            warning={prefWarn}
          >
            <PercentInput id="wf-pref" value={wf.preferred_return_rate}
              onChange={(v) => updateConfig(`${base}.preferred_return_rate`, v)}
              min={0.01} max={0.20}
            />
          </F>

          <F label="Compounding" id="wf-comp"
            tip="How unpaid preferred return compounds:\n\n• Annual: most common; slightly favors GP\n• Monthly: slightly more favorable to LP"
            helper="Annual is most common"
          >
            <Select id="wf-comp" value={wf.preferred_return_compounding}
              onChange={(v) => updateConfig(`${base}.preferred_return_compounding`, v as PrefCompounding)}
              options={COMP_OPTIONS}
            />
          </F>

          <F label="Return of Capital First" id="wf-roc" className="col-span-2"
            tip="If on: LP and GP receive 100% return of invested capital before any preferred return is distributed.\n\nStandard in most JV structures."
            helper="Standard in most JV structures • ROC before pref distribution"
          >
            <Toggle id="wf-roc"
              checked={wf.return_of_capital_first}
              onChange={(v) => updateConfig(`${base}.return_of_capital_first`, v)}
              label="Return all invested capital before distributing preferred return"
            />
          </F>
        </div>
      </Card>

      {/* 3. GP Catch-Up */}
      <Card
        title="GP Catch-Up"
        description="After LP pref is paid, GP catches up to its promote share."
        action={
          <Toggle
            checked={wf.gp_catchup_enabled}
            onChange={(v) => updateConfig(`${base}.gp_catchup_enabled`, v)}
          />
        }
      >
        {wf.gp_catchup_enabled && (
          <F label="Catch-Up %" id="wf-catchup"
            tip="During the catch-up phase, GP receives this % of all distributions until caught up.\n\n• 100%: all distributions go to GP until caught up\n• 50%: split 50/50 until GP is caught up\n\nTypical: 50%."
            helper="Typical: 50% • GP's share during catch-up phase"
          >
            <PercentInput id="wf-catchup" value={wf.gp_catchup_pct}
              onChange={(v) => updateConfig(`${base}.gp_catchup_pct`, v)}
            />
          </F>
        )}
      </Card>

      {/* 4. Promote Tiers */}
      <Card
        title="Promote Tiers"
        description="LP/GP profit split above pref. Each tier activates when the hurdle is exceeded."
        action={
          wf.tiers.length < 3 ? (
            <button onClick={addTier}
              className="rounded px-2 py-1 text-xs font-medium"
              style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}>
              + Add Tier
            </button>
          ) : undefined
        }
      >
        <div className="flex flex-col gap-3">
          {wf.tiers.map((tier, idx) => (
            <TierRow
              key={idx}
              tier={tier}
              idx={idx}
              isLast={idx === wf.tiers.length - 1}
              canRemove={wf.tiers.length > 1}
              irrError={tierOrderErr[idx]}
              onRemove={() => removeTier(idx)}
              onUpdate={(field, val) => updateConfig(`${base}.tiers.${idx}.${field}`, val)}
            />
          ))}
        </div>

        <p className="mt-3 rounded-lg border px-3 py-2 text-xs leading-relaxed"
          style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB', color: '#6B7280' }}>
          Waterfall reads top-to-bottom: Tier 1 splits apply until the IRR/EM hurdle is met, then Tier 2 kicks in.
          The final tier (no hurdle) catches all remaining profit.
        </p>
      </Card>
    </div>
  );
}

// ── TierRow ───────────────────────────────────────────────────────────────

function TierRow({ tier, idx, isLast, canRemove, irrError, onRemove, onUpdate }: {
  tier: WaterfallTier;
  idx: number;
  isLast: boolean;
  canRemove: boolean;
  irrError?: string;
  onRemove: () => void;
  onUpdate: (field: string, val: unknown) => void;
}) {
  return (
    <div className="rounded-lg border px-4 py-3" style={{ borderColor: '#E5E7EB' }}>
      <div className="mb-3 flex items-center justify-between">
        <span className="text-xs font-semibold" style={{ color: '#374151' }}>
          Tier {idx + 1}{isLast ? ' — Residual' : ''}
        </span>
        {canRemove && (
          <button onClick={onRemove} className="text-xs hover:underline" style={{ color: '#9CA3AF' }}>
            Remove
          </button>
        )}
      </div>

      <div className="grid grid-cols-4 gap-3">
        <TierCell label="IRR Hurdle" helper={!isLast ? 'e.g. 12%, 18%' : 'Catches all remaining'} error={irrError}>
          {!isLast ? (
            <PercentInput id={`t${idx}-irr`} value={tier.irr_hurdle ?? 0}
              onChange={(v) => onUpdate('irr_hurdle', v || null)} min={0.01} max={1.0} />
          ) : <Dash />}
        </TierCell>

        <TierCell label="EM Hurdle" helper={!isLast ? 'e.g. 1.5x, 2.0x' : 'No hurdle needed'}>
          {!isLast ? (
            <NumberInput id={`t${idx}-em`} value={tier.em_hurdle ?? 0}
              onChange={(v) => onUpdate('em_hurdle', v || null)}
              min={1.1} max={5} step={0.1} suffix="x" />
          ) : <Dash />}
        </TierCell>

        <TierCell label="LP Split" helper="LP share in tier">
          <PercentInput id={`t${idx}-lp`} value={tier.lp_split}
            onChange={(v) => {
              onUpdate('lp_split', v);
              onUpdate('gp_split', Math.round((1 - v) * 10000) / 10000);
            }}
            max={1.0}
          />
        </TierCell>

        <TierCell label="GP Split" helper="GP promote (carry)">
          <PercentInput id={`t${idx}-gp`} value={tier.gp_split}
            onChange={(v) => {
              onUpdate('gp_split', v);
              onUpdate('lp_split', Math.round((1 - v) * 10000) / 10000);
            }}
            max={0.50}
          />
        </TierCell>
      </div>
    </div>
  );
}

function TierCell({ label, helper, error, children }: { label: string; helper: string; error?: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>{label}</label>
      {children}
      {error
        ? <p className="text-xs" style={{ color: '#DC2626' }}>⚠ {error}</p>
        : <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>}
    </div>
  );
}

function Dash() {
  return (
    <div className="flex h-9 items-center rounded-md border px-3 text-sm" style={{ borderColor: '#E5E7EB', color: '#9CA3AF' }}>—</div>
  );
}

function EqItem({ label, value, navy }: { label: string; value: string; navy?: boolean }) {
  return (
    <div className="text-center">
      <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>{label}</p>
      <p className="mt-0.5 font-mono text-sm font-bold" style={{ color: navy ? '#1F4981' : '#1A1A2E' }}>{value}</p>
    </div>
  );
}
