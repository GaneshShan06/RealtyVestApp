/**
 * Section6_Waterfall — Step 6: Equity & Waterfall
 *
 * Sections:
 *   1. Capital Split (LP / GP %)
 *   2. Preferred Return settings
 *   3. GP Catch-Up
 *   4. Promote Tiers (up to 3, with IRR & EM hurdles)
 *
 * Calculated display: Total equity required | LP equity | GP equity
 */
import { useState }             from 'react';
import { useProjectStore }      from '../../store/projectStore';
import { usePreviewStore, fmtK } from '../../store/previewStore';
import { PercentInput, NumberInput, Select, Toggle } from '../ui';
import { SectionCard }          from '../ui/SectionCard';
import type { PrefCompounding, WaterfallTier } from '../../types/project';

// ── Tooltip ──────────────────────────────────────────────────────────────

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

// ── Field wrapper ─────────────────────────────────────────────────────────

function F({ label, id, tip, helper, children, className }: {
  label: string; id: string; tip?: string; helper?: string;
  children: React.ReactNode; className?: string;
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
      {helper && <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>}
    </div>
  );
}

// ── Compounding options ───────────────────────────────────────────────────

const COMPOUNDING_OPTIONS: { value: PrefCompounding; label: string }[] = [
  { value: 'annual',  label: 'Annual' },
  { value: 'monthly', label: 'Monthly' },
];

// ── Empty tier factory ────────────────────────────────────────────────────

function emptyTier(): WaterfallTier {
  return { irr_hurdle: 0.20, em_hurdle: null, lp_split: 0.70, gp_split: 0.30 };
}

// ── Component ─────────────────────────────────────────────────────────────

export function Section6_Waterfall() {
  const { config, updateConfig } = useProjectStore();
  const metrics = usePreviewStore((s) => s.metrics);
  const wf   = config.waterfall;
  const base = 'waterfall';

  function addTier() {
    updateConfig(`${base}.tiers`, [...wf.tiers, emptyTier()]);
  }

  function removeTier(idx: number) {
    updateConfig(`${base}.tiers`, wf.tiers.filter((_, i) => i !== idx));
  }

  // Equity display from live preview or placeholder
  const totalEquity = metrics?.total_equity_required;
  const lpEquity    = totalEquity ? totalEquity * wf.lp_equity_pct : null;
  const gpEquity    = totalEquity ? totalEquity * wf.gp_equity_pct : null;

  return (
    <div className="flex flex-col gap-4">

      {/* Equity summary banner (if preview data available) */}
      {totalEquity && (
        <div className="grid grid-cols-3 gap-3 rounded-xl border p-3" style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}>
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>Total Equity Required</p>
            <p className="mt-0.5 font-mono text-base font-bold" style={{ color: '#1F4981' }}>{fmtK(totalEquity)}</p>
          </div>
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>LP Equity ({(wf.lp_equity_pct * 100).toFixed(0)}%)</p>
            <p className="mt-0.5 font-mono text-base font-bold" style={{ color: '#1A1A2E' }}>{fmtK(lpEquity!)}</p>
          </div>
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide" style={{ color: '#9CA3AF' }}>GP Equity ({(wf.gp_equity_pct * 100).toFixed(0)}%)</p>
            <p className="mt-0.5 font-mono text-base font-bold" style={{ color: '#1A1A2E' }}>{fmtK(gpEquity!)}</p>
          </div>
        </div>
      )}

      {/* ── 1. Capital Split ─────────────────────────────────────── */}
      <SectionCard
        title="Capital Split"
        description="LP and GP equity contributions as a % of total required equity."
      >
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">
          <F label="LP Equity %" id="wf-lp"
            tip={`Limited Partner's share of total required equity.\n\nInstitutional LPs (pension funds, family offices, co-investors) typically take 85–95% of the equity.\n\nHigher LP % = less GP skin in the game, which may concern some LPs.`}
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
            tip={`General Partner / Sponsor's co-investment as % of total equity.\n\nAuto-calculated as 100% − LP%. Set by adjusting LP% above.\n\nTypical: 5–15%. Represents the sponsor's "skin in the game."`}
            helper="Auto-calculated as 100% − LP% • Sponsor co-invest"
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
      </SectionCard>

      {/* ── 2. Preferred Return ──────────────────────────────────── */}
      <SectionCard
        title="Preferred Return"
        description="Priority annual return to LP before GP receives any profit share."
      >
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">
          <F label="Preferred Return" id="wf-pref"
            tip={`Annual preferred return rate on invested equity capital.\n\nThe LP receives this return before any promote/carry is shared with the GP.\n\nTypical: 6–10%. 8% is the most common market rate for multifamily deals.`}
            helper="Typical: 6–10% • LP receives this before GP profit share"
          >
            <PercentInput id="wf-pref" value={wf.preferred_return_rate}
              onChange={(v) => updateConfig(`${base}.preferred_return_rate`, v)}
              max={0.20}
            />
          </F>

          <F label="Compounding" id="wf-comp"
            tip={`How the preferred return compounds if not fully paid in the current period.\n\n• Annual: compounds once per year (most common, slightly favors the GP)\n• Monthly: compounds monthly (more favorable to LP, becomes significant over long holds)`}
            helper="Annual is most common • Monthly slightly favors LP"
          >
            <Select id="wf-comp" value={wf.preferred_return_compounding}
              onChange={(v) => updateConfig(`${base}.preferred_return_compounding`, v as PrefCompounding)}
              options={COMPOUNDING_OPTIONS}
            />
          </F>

          <F label="Return of Capital First" id="wf-roc" className="col-span-2"
            tip={`If enabled: LP and GP receive 100% return of their invested capital (pro-rata) before any preferred return is distributed.\n\nThis is standard market practice in most JV structures. Turning it off means distributions start earlier but investors haven't recovered their principal.`}
            helper="Standard in most JV structures • LP and GP get capital back before profit split"
          >
            <Toggle id="wf-roc"
              checked={wf.return_of_capital_first}
              onChange={(v) => updateConfig(`${base}.return_of_capital_first`, v)}
              label="Return all invested capital before distributing preferred return"
            />
          </F>
        </div>
      </SectionCard>

      {/* ── 3. GP Catch-Up ──────────────────────────────────────── */}
      <SectionCard
        title="GP Catch-Up"
        description="After LP's preferred return is paid, GP catches up to its promote share."
        action={
          <Toggle
            checked={wf.gp_catchup_enabled}
            onChange={(v) => updateConfig(`${base}.gp_catchup_enabled`, v)}
          />
        }
      >
        {wf.gp_catchup_enabled && (
          <F label="Catch-Up %" id="wf-catchup"
            tip={`During the catch-up phase, the GP receives this % of all distributions until it has "caught up" to its pro-rata share of total profits.\n\n• 100% catch-up: all distributions go to GP until it's caught up\n• 50% catch-up: distributions split 50/50 until GP is caught up\n\nTypical: 50%. Full 100% catch-up is more GP-friendly.`}
            helper="Typical: 50% • % of distributions to GP during catch-up phase"
          >
            <PercentInput id="wf-catchup" value={wf.gp_catchup_pct}
              onChange={(v) => updateConfig(`${base}.gp_catchup_pct`, v)}
            />
          </F>
        )}
      </SectionCard>

      {/* ── 4. Promote Tiers ────────────────────────────────────── */}
      <SectionCard
        title="Promote Tiers"
        description="LP/GP profit split above pref. Each tier activates when the hurdle is exceeded."
        action={
          wf.tiers.length < 3
            ? (
              <button
                onClick={addTier}
                className="rounded px-2 py-1 text-xs font-medium"
                style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}
              >
                + Add Tier
              </button>
            )
            : undefined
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
              onRemove={() => removeTier(idx)}
              base={base}
              updateConfig={updateConfig}
            />
          ))}
        </div>

        {/* Helper text below tier table */}
        <p className="mt-3 rounded-lg border px-3 py-2 text-xs leading-relaxed"
          style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB', color: '#6B7280' }}>
          Waterfall reads top-to-bottom: Tier 1 splits apply until the IRR/EM hurdle is met, then Tier 2 kicks in, and so on.
          The final tier (no hurdle) catches all remaining profit.
        </p>
      </SectionCard>

    </div>
  );
}

// ── TierRow ───────────────────────────────────────────────────────────────

interface TierRowProps {
  tier: WaterfallTier;
  idx: number;
  isLast: boolean;
  canRemove: boolean;
  onRemove: () => void;
  base: string;
  updateConfig: (path: string, value: unknown) => void;
}

function TierRow({ tier, idx, isLast, canRemove, onRemove, base, updateConfig }: TierRowProps) {
  const tierLabel = isLast ? `Tier ${idx + 1} — Residual` : `Tier ${idx + 1}`;

  return (
    <div className="rounded-lg border px-4 py-3" style={{ borderColor: '#E5E7EB' }}>
      <div className="mb-3 flex items-center justify-between">
        <span className="text-xs font-semibold" style={{ color: '#374151' }}>{tierLabel}</span>
        {canRemove && (
          <button onClick={onRemove} className="text-xs hover:underline" style={{ color: '#9CA3AF' }}>
            Remove
          </button>
        )}
      </div>

      <div className="grid grid-cols-4 gap-3">
        {/* IRR Hurdle */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
            IRR Hurdle
          </label>
          {!isLast ? (
            <PercentInput
              id={`tier-irr-${idx}`}
              value={tier.irr_hurdle ?? 0}
              onChange={(v) => updateConfig(`${base}.tiers.${idx}.irr_hurdle`, v || null)}
              max={1.0}
            />
          ) : (
            <div className="flex h-9 items-center rounded-md border px-3 text-sm"
              style={{ borderColor: '#E5E7EB', color: '#9CA3AF' }}>
              —
            </div>
          )}
          <p className="text-xs" style={{ color: '#9CA3AF' }}>
            {!isLast ? 'e.g. 12%, 18%' : 'Catches all remaining'}
          </p>
        </div>

        {/* EM Hurdle */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
            EM Hurdle
          </label>
          {!isLast ? (
            <NumberInput
              id={`tier-em-${idx}`}
              value={tier.em_hurdle ?? 0}
              onChange={(v) => updateConfig(`${base}.tiers.${idx}.em_hurdle`, v || null)}
              min={1} max={5} step={0.1} suffix="x"
            />
          ) : (
            <div className="flex h-9 items-center rounded-md border px-3 text-sm"
              style={{ borderColor: '#E5E7EB', color: '#9CA3AF' }}>
              —
            </div>
          )}
          <p className="text-xs" style={{ color: '#9CA3AF' }}>
            {!isLast ? 'e.g. 1.5x, 2.0x' : 'No hurdle needed'}
          </p>
        </div>

        {/* LP Split */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
            LP Split
          </label>
          <PercentInput
            id={`tier-lp-${idx}`}
            value={tier.lp_split}
            onChange={(v) => {
              updateConfig(`${base}.tiers.${idx}.lp_split`, v);
              updateConfig(`${base}.tiers.${idx}.gp_split`, Math.round((1 - v) * 10000) / 10000);
            }}
            max={1.0}
          />
          <p className="text-xs" style={{ color: '#9CA3AF' }}>LP's share in tier</p>
        </div>

        {/* GP Split */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
            GP Split
          </label>
          <PercentInput
            id={`tier-gp-${idx}`}
            value={tier.gp_split}
            onChange={(v) => {
              updateConfig(`${base}.tiers.${idx}.gp_split`, v);
              updateConfig(`${base}.tiers.${idx}.lp_split`, Math.round((1 - v) * 10000) / 10000);
            }}
            max={0.50}
          />
          <p className="text-xs" style={{ color: '#9CA3AF' }}>GP promote (carry)</p>
        </div>
      </div>
    </div>
  );
}
