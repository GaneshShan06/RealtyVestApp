/**
 * UnitMixRevenue — Step 2: Unit Mix & Revenue
 *
 * Features:
 *  - Live summary bar: total units, net SF, gross revenue (condo) / annual rent (BTR)
 *  - Dynamic unit mix table: Add (max 6) / Remove (min 1)
 *  - Per-cell inline validation on blur (red border + error text under table)
 *  - Deposit structure sub-table (condo/townhome only) with coverage total
 *  - BTR mode: rent/vacancy columns instead of price columns
 *  - BTR exit assumptions card (OpEx, cap rate, disposition cost)
 */
import { useMemo, useState } from 'react';
import { useProjectStore }   from '../../store/projectStore';
import { NumberInput, PercentInput, DollarInput } from '../ui';
import type { UnitMix, UnitTypeEnum, AssetType } from '../../types/project';

// ── Tooltip ───────────────────────────────────────────────────────────────

function Tip({ text }: { text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex items-center">
      <button type="button" aria-label="More info"
        className="ml-1 inline-flex h-4 w-4 flex-shrink-0 items-center justify-center rounded-full text-xs focus:outline-none"
        style={{ backgroundColor: '#E5E7EB', color: '#6B7280' }}
        onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}
      >?</button>
      {open && (
        <span className="absolute left-6 top-0 z-50 w-56 rounded-lg p-3 text-xs leading-relaxed shadow-xl"
          style={{ backgroundColor: '#1A1A2E', color: '#E5E7EB', whiteSpace: 'pre-line' }}>
          {text}
          <span className="absolute -left-1 top-2.5 h-2 w-2 rotate-45" style={{ backgroundColor: '#1A1A2E' }} />
        </span>
      )}
    </span>
  );
}

// ── Helpers ───────────────────────────────────────────────────────────────

const UNIT_TYPE_OPTIONS: { value: UnitTypeEnum; label: string }[] = [
  { value: 'studio',    label: 'Studio' },
  { value: '1br',       label: '1 Bedroom' },
  { value: '2br',       label: '2 Bedrooms' },
  { value: '3br',       label: '3 Bedrooms' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'custom',    label: 'Custom' },
];

function fmtM(n: number): string {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000)     return `$${Math.round(n / 1_000).toLocaleString()}K`;
  return `$${Math.round(n).toLocaleString()}`;
}
function fmtSF(n: number): string { return `${Math.round(n).toLocaleString()} SF`; }
function fmtCount(n: number): string { return n.toLocaleString(); }

function newUnit(type: UnitTypeEnum = '1br'): UnitMix {
  return {
    type,
    custom_name:        null,
    count:              10,
    avg_sf:             800,
    base_price_per_sf:  700,
    price_appreciation: 0.03,
    base_rent_per_mo:   2000,
    rent_appreciation:  0.03,
    vacancy_rate:       0.05,
    retail_sf:          0,
    retail_nnn_rent:    30,
    retail_cap_rate:    0.065,
  };
}

// ── Types ─────────────────────────────────────────────────────────────────

type RowErrors = Partial<Record<'count' | 'avg_sf' | 'price_per_sf' | 'rent', string>>;

// ── Section header helper ─────────────────────────────────────────────────

function SectionHeader({ title, action }: { title: string; action?: React.ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between">
      <h3 className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>{title}</h3>
      {action}
    </div>
  );
}

// ── Column header cell ─────────────────────────────────────────────────────

function TH({ children, right }: { children?: React.ReactNode; right?: boolean }) {
  return (
    <th
      className={`px-2 py-2.5 text-xs font-semibold uppercase tracking-wide ${right ? 'text-right' : 'text-left'}`}
      style={{ color: '#6B7280' }}
    >
      {children}
    </th>
  );
}

// ── Read-only table cell ───────────────────────────────────────────────────

function CalcCell({ value, highlight }: { value: string; highlight?: boolean }) {
  return (
    <td className="px-2 py-1.5 text-right">
      <span
        className="font-mono text-xs font-semibold"
        style={{ color: highlight ? '#16A34A' : '#1F4981' }}
      >
        {value}
      </span>
    </td>
  );
}

// ── Main component ─────────────────────────────────────────────────────────

export function UnitMixRevenue() {
  const { config, updateConfig } = useProjectStore();
  const phase       = config.phases[0];
  const unitMix     = phase.unit_mix;
  const deposits    = phase.deposit_structure;
  const costs       = phase.costs;
  const assetType   = config.asset_type as AssetType;
  const isCondo     = assetType === 'condo' || assetType === 'townhome' || assetType === 'mixed_use';
  const isBtr       = assetType === 'btr';

  const [rowErrors, setRowErrors] = useState<Record<number, RowErrors>>({});

  // ── Row mutation helpers ─────────────────────────────────────────────────

  function addUnit() {
    if (unitMix.length >= 6) return;
    updateConfig('phases.0.unit_mix', [...unitMix, newUnit('custom')]);
  }

  function removeUnit(idx: number) {
    if (unitMix.length <= 1) return;
    const next = unitMix.filter((_, i) => i !== idx);
    updateConfig('phases.0.unit_mix', next);
    setRowErrors((prev) => {
      const cleaned: Record<number, RowErrors> = {};
      Object.entries(prev).forEach(([k, v]) => {
        const n = Number(k);
        if (n !== idx) cleaned[n > idx ? n - 1 : n] = v;
      });
      return cleaned;
    });
  }

  function setError(rowIdx: number, field: keyof RowErrors, msg: string | undefined) {
    setRowErrors((prev) => {
      const row = { ...prev[rowIdx] };
      if (msg) row[field] = msg;
      else delete row[field];
      const next = { ...prev, [rowIdx]: row };
      if (Object.keys(next[rowIdx]).length === 0) delete next[rowIdx];
      return next;
    });
  }

  // ── Live calculations ────────────────────────────────────────────────────

  const totals = useMemo(() => {
    const totalUnits   = unitMix.reduce((s, u) => s + u.count, 0);
    const totalNetSF   = unitMix.reduce((s, u) => s + u.count * u.avg_sf, 0);
    const grossRevenue = unitMix.reduce((s, u) => s + u.count * u.avg_sf * u.base_price_per_sf, 0);
    const annualRent   = unitMix.reduce((s, u) => s + u.count * u.base_rent_per_mo * 12 * (1 - u.vacancy_rate), 0);
    return { totalUnits, totalNetSF, grossRevenue, annualRent };
  }, [unitMix]);

  const depositCoverage = useMemo(
    () => deposits.reduce((s, d) => s + d.pct_of_price, 0),
    [deposits],
  );

  // ── Summary bar ──────────────────────────────────────────────────────────

  return (
    <div className="flex flex-col gap-8">

      {/* Live summary bar */}
      <div className="grid grid-cols-3 gap-3 rounded-xl border px-5 py-4" style={{ borderColor: '#E5E7EB', backgroundColor: '#F8F9FA' }}>
        <SummaryMetric
          label="Total Units"
          value={fmtCount(totals.totalUnits)}
          sub="across all types"
        />
        <SummaryMetric
          label="Total Net SF"
          value={fmtSF(totals.totalNetSF)}
          sub="net sellable / rentable"
        />
        {isBtr ? (
          <SummaryMetric
            label="Annual Gross Rent"
            value={fmtM(totals.annualRent)}
            sub="at stabilization (exc. vacancy)"
            highlight
          />
        ) : (
          <SummaryMetric
            label="Gross Revenue"
            value={fmtM(totals.grossRevenue)}
            sub="before costs & commissions"
            highlight
          />
        )}
      </div>

      {/* ── Unit mix table ────────────────────────────────────────────── */}
      <div>
        <SectionHeader
          title={isBtr ? 'Unit Mix — Rental' : 'Unit Mix'}
          action={
            unitMix.length < 6 ? (
              <button
                type="button"
                onClick={addUnit}
                className="flex items-center gap-1 rounded-md px-3 py-1.5 text-xs font-semibold transition-colors"
                style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}
              >
                + Add Unit Type
              </button>
            ) : (
              <span className="text-xs" style={{ color: '#9CA3AF' }}>Max 6 types</span>
            )
          }
        />

        <div className="overflow-x-auto rounded-lg border" style={{ borderColor: '#E5E7EB' }}>
          <table className="w-full min-w-max text-sm">
            <thead style={{ backgroundColor: '#F8F9FA', borderBottom: '1px solid #E5E7EB' }}>
              <tr>
                <TH>Unit Type</TH>
                <TH right>Count</TH>
                <TH right>Avg SF</TH>
                {isCondo && <TH right>Price / SF</TH>}
                {isCondo && <TH right>Appreciation</TH>}
                {isBtr   && <TH right>Rent / mo</TH>}
                {isBtr   && <TH right>Rent Growth</TH>}
                {isBtr   && <TH right>Vacancy</TH>}
                <TH right>{isBtr ? '≈ Annual Rent' : '≈ Avg Unit Price'}</TH>
                <TH>{/* actions */}</TH>
              </tr>
            </thead>

            <tbody>
              {unitMix.map((unit, idx) => {
                const errs = rowErrors[idx] ?? {};
                const avgPrice  = unit.avg_sf * unit.base_price_per_sf;
                const annRent   = unit.base_rent_per_mo * 12 * (1 - unit.vacancy_rate);
                const hasError  = Object.keys(errs).length > 0;

                return (
                  <tr key={idx} style={{ borderTop: idx > 0 ? '1px solid #F3F4F6' : undefined }}>
                    {/* Error indicator */}
                    {hasError && (
                      <td colSpan={99} style={{ display: 'none' }} /> // placeholder
                    )}

                    {/* Unit type select */}
                    <td className="px-2 py-1.5">
                      <div className="flex items-center gap-1.5">
                        {hasError && (
                          <span
                            title={Object.values(errs).join('; ')}
                            className="flex h-4 w-4 flex-shrink-0 items-center justify-center rounded-full text-xs font-bold"
                            style={{ backgroundColor: '#FEE2E2', color: '#DC2626' }}
                          >
                            !
                          </span>
                        )}
                        <select
                          value={unit.type}
                          onChange={(e) => updateConfig(`phases.0.unit_mix.${idx}.type`, e.target.value as UnitTypeEnum)}
                          className="h-8 rounded-md border px-2 text-xs"
                          style={{ borderColor: '#E5E7EB', color: '#1A1A2E', minWidth: '110px' }}
                        >
                          {UNIT_TYPE_OPTIONS.map((o) => (
                            <option key={o.value} value={o.value}>{o.label}</option>
                          ))}
                        </select>
                      </div>
                    </td>

                    {/* Count */}
                    <td className="px-2 py-1.5">
                      <NumberInput
                        value={unit.count}
                        onChange={(v) => {
                          updateConfig(`phases.0.unit_mix.${idx}.count`, v);
                          setError(idx, 'count', v < 1 ? 'Min 1 unit' : undefined);
                        }}
                        min={1} max={500} step={1}
                        className={`w-20 text-right ${errs.count ? 'border-red-400' : ''}`}
                      />
                    </td>

                    {/* Avg SF */}
                    <td className="px-2 py-1.5">
                      <NumberInput
                        value={unit.avg_sf}
                        onChange={(v) => {
                          updateConfig(`phases.0.unit_mix.${idx}.avg_sf`, v);
                          setError(idx, 'avg_sf',
                            v < 200   ? 'Min 200 SF' :
                            v > 5000  ? 'Max 5,000 SF' : undefined);
                        }}
                        min={200} max={5000} step={10}
                        suffix="SF"
                        className={`w-24 ${errs.avg_sf ? 'border-red-400' : ''}`}
                      />
                    </td>

                    {/* Condo: Price/SF */}
                    {isCondo && (
                      <td className="px-2 py-1.5">
                        <NumberInput
                          value={unit.base_price_per_sf}
                          onChange={(v) => {
                            updateConfig(`phases.0.unit_mix.${idx}.base_price_per_sf`, v);
                            setError(idx, 'price_per_sf',
                              v < 100  ? 'Min $100/SF' :
                              v > 5000 ? 'Max $5,000/SF' : undefined);
                          }}
                          min={100} max={5000} step={10}
                          prefix="$" suffix="/SF"
                          className={`w-28 ${errs.price_per_sf ? 'border-red-400' : ''}`}
                        />
                      </td>
                    )}

                    {/* Condo: Appreciation */}
                    {isCondo && (
                      <td className="px-2 py-1.5">
                        <PercentInput
                          value={unit.price_appreciation}
                          onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.price_appreciation`, v)}
                          max={0.15}
                          placeholder="3.0"
                        />
                      </td>
                    )}

                    {/* BTR: Rent/mo */}
                    {isBtr && (
                      <td className="px-2 py-1.5">
                        <DollarInput
                          value={unit.base_rent_per_mo}
                          onChange={(v) => {
                            updateConfig(`phases.0.unit_mix.${idx}.base_rent_per_mo`, v);
                            setError(idx, 'rent',
                              v < 500   ? 'Min $500/mo' :
                              v > 10000 ? 'Max $10,000/mo' : undefined);
                          }}
                          min={500} max={10000} step={50}
                          className={`w-28 ${errs.rent ? 'border-red-400' : ''}`}
                        />
                      </td>
                    )}

                    {/* BTR: Rent Growth */}
                    {isBtr && (
                      <td className="px-2 py-1.5">
                        <PercentInput
                          value={unit.rent_appreciation}
                          onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.rent_appreciation`, v)}
                          max={0.10}
                        />
                      </td>
                    )}

                    {/* BTR: Vacancy */}
                    {isBtr && (
                      <td className="px-2 py-1.5">
                        <PercentInput
                          value={unit.vacancy_rate}
                          onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.vacancy_rate`, v)}
                          max={0.30}
                        />
                      </td>
                    )}

                    {/* Calculated column */}
                    <CalcCell
                      value={isBtr ? fmtM(annRent) : fmtM(avgPrice)}
                    />

                    {/* Remove */}
                    <td className="px-2 py-1.5 text-center">
                      <button
                        type="button"
                        onClick={() => removeUnit(idx)}
                        disabled={unitMix.length <= 1}
                        className="rounded p-1 text-xs transition-colors disabled:opacity-0"
                        style={{ color: '#9CA3AF' }}
                        title="Remove row"
                      >
                        ✕
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>

            {/* Footer totals */}
            <tfoot style={{ borderTop: '2px solid #E5E7EB', backgroundColor: '#F8F9FA' }}>
              <tr>
                <td className="px-2 py-2 text-xs font-semibold" style={{ color: '#374151' }}>
                  Total
                </td>
                <td className="px-2 py-2 text-right">
                  <span className="font-mono text-xs font-bold" style={{ color: '#1F4981' }}>
                    {totals.totalUnits.toLocaleString()} units
                  </span>
                </td>
                <td className="px-2 py-2 text-right">
                  <span className="font-mono text-xs font-bold" style={{ color: '#1F4981' }}>
                    {fmtSF(totals.totalNetSF)}
                  </span>
                </td>
                {/* fill remaining cols */}
                {isCondo && <td colSpan={2} />}
                {isBtr   && <td colSpan={3} />}
                <td className="px-2 py-2 text-right">
                  <span className="font-mono text-xs font-bold" style={{ color: '#16A34A' }}>
                    {isBtr ? fmtM(totals.annualRent) : fmtM(totals.grossRevenue)}
                  </span>
                </td>
                <td />
              </tr>
            </tfoot>
          </table>
        </div>

        {/* Per-row error summary */}
        {Object.entries(rowErrors).map(([idx, errs]) =>
          Object.entries(errs).map(([field, msg]) => (
            <p key={`${idx}-${field}`} className="mt-1 text-xs" style={{ color: '#DC2626' }}>
              Row {Number(idx) + 1} ({unitMix[Number(idx)]?.type ?? '?'}): {msg}
            </p>
          ))
        )}

        <p className="mt-1.5 text-xs" style={{ color: '#9CA3AF' }}>
          {isBtr
            ? 'Typical: $1,800–$3,000/mo primary markets • Vacancy 5% is standard for stabilized BTR'
            : 'Typical: 50–250 units • $400–$900/SF for most US markets • More types = better pricing accuracy'}
        </p>
      </div>

      {/* ── Deposit structure (condo / townhome / mixed_use) ──────────── */}
      {isCondo && (
        <div>
          <SectionHeader
            title="Deposit Structure"
            action={
              deposits.length < 5 ? (
                <button
                  type="button"
                  onClick={() => {
                    const next = [
                      ...deposits,
                      {
                        deposit_num:       deposits.length + 1,
                        pct_of_price:      0.05,
                        months_after_sale: deposits.length * 6,
                      },
                    ];
                    updateConfig('phases.0.deposit_structure', next);
                  }}
                  className="flex items-center gap-1 rounded-md px-3 py-1.5 text-xs font-semibold"
                  style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}
                >
                  + Add Deposit
                </button>
              ) : (
                <span className="text-xs" style={{ color: '#9CA3AF' }}>Max 5 deposits</span>
              )
            }
          />
          <p className="mb-3 text-xs" style={{ color: '#9CA3AF' }}>
            Tranches collected from buyer between signing and final closing. Total is typically 15–25% of the purchase price.
          </p>

          <div className="overflow-x-auto rounded-lg border" style={{ borderColor: '#E5E7EB' }}>
            <table className="w-full text-sm">
              <thead style={{ backgroundColor: '#F8F9FA', borderBottom: '1px solid #E5E7EB' }}>
                <tr>
                  <TH>#</TH>
                  <TH right>Deposit %</TH>
                  <TH right>Timing</TH>
                  <TH>{/* remove */}</TH>
                </tr>
              </thead>
              <tbody>
                {deposits.map((dep, idx) => (
                  <tr key={idx} style={{ borderTop: idx > 0 ? '1px solid #F3F4F6' : undefined }}>
                    <td className="px-3 py-2">
                      <span className="text-xs font-semibold" style={{ color: '#374151' }}>
                        Deposit {dep.deposit_num}
                      </span>
                    </td>
                    <td className="px-2 py-1.5">
                      <PercentInput
                        value={dep.pct_of_price}
                        onChange={(v) => updateConfig(`phases.0.deposit_structure.${idx}.pct_of_price`, v)}
                        min={0.01} max={0.50}
                      />
                    </td>
                    <td className="px-2 py-1.5">
                      <NumberInput
                        value={dep.months_after_sale}
                        onChange={(v) => updateConfig(`phases.0.deposit_structure.${idx}.months_after_sale`, v)}
                        min={0} max={36} step={1}
                        suffix=" mo after sale"
                      />
                    </td>
                    <td className="px-2 py-1.5 text-center">
                      <button
                        type="button"
                        disabled={deposits.length <= 1}
                        onClick={() => {
                          const next = deposits
                            .filter((_, i) => i !== idx)
                            .map((d, i) => ({ ...d, deposit_num: i + 1 }));
                          updateConfig('phases.0.deposit_structure', next);
                        }}
                        className="rounded p-1 text-xs disabled:opacity-0"
                        style={{ color: '#9CA3AF' }}
                      >
                        ✕
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Coverage total */}
          <div className="mt-2 flex items-center justify-between rounded-lg px-4 py-2.5" style={{ backgroundColor: '#F8F9FA' }}>
            <span className="text-xs font-medium" style={{ color: '#374151' }}>Total deposit coverage</span>
            <div className="flex items-center gap-2">
              <span className="font-mono text-sm font-bold" style={{ color: depositCoverage >= 0.15 ? '#16A34A' : '#F59E0B' }}>
                {(depositCoverage * 100).toFixed(1)}%
              </span>
              <span className="text-xs" style={{ color: '#9CA3AF' }}>of purchase price</span>
              {depositCoverage < 0.10 && (
                <span className="rounded-full px-2 py-0.5 text-xs font-medium" style={{ backgroundColor: '#FEF9C3', color: '#92400E' }}>
                  Low — typical is 15–25%
                </span>
              )}
            </div>
          </div>
          <p className="mt-1 text-xs" style={{ color: '#9CA3AF' }}>
            Typical: 5% at signing + 5% at 6 months + 5% at 12 months = 15% total
          </p>
        </div>
      )}

      {/* ── BTR exit assumptions ─────────────────────────────────────── */}
      {isBtr && (
        <div>
          <SectionHeader title="BTR Exit Assumptions" />
          <p className="mb-4 text-xs" style={{ color: '#9CA3AF' }}>
            Applied at the portfolio level when calculating NOI and disposition proceeds.
          </p>
          <div className="grid grid-cols-3 gap-4">
            <FieldCard
              label="OpEx Ratio"
              helperText="Typical: 35–45% • Operating expenses as % of gross rental income"
              tooltip="Operating expenses include management, maintenance, insurance, taxes, and reserves. Does not include debt service."
            >
              <PercentInput
                value={costs.opex_ratio}
                onChange={(v) => updateConfig('phases.0.costs.opex_ratio', v)}
                min={0.20} max={0.70}
              />
            </FieldCard>

            <FieldCard
              label="Exit Cap Rate"
              helperText="Typical: 4.5–6.0% • Applied to Year 1 NOI at exit"
              tooltip="The cap rate used to determine the exit/disposition value of the property. Lower cap rate = higher valuation."
            >
              <PercentInput
                value={costs.exit_cap_rate}
                onChange={(v) => updateConfig('phases.0.costs.exit_cap_rate', v)}
                min={0.02} max={0.12}
              />
            </FieldCard>

            <FieldCard
              label="Disposition Cost"
              helperText="Typical: 1.0–2.0% • Brokerage fees at sale"
              tooltip="Selling costs including broker commission, legal fees, and title insurance paid at disposition."
            >
              <PercentInput
                value={costs.disposition_cost_pct}
                onChange={(v) => updateConfig('phases.0.costs.disposition_cost_pct', v)}
                min={0} max={0.05}
              />
            </FieldCard>
          </div>
        </div>
      )}

    </div>
  );
}

// ── Local sub-components ──────────────────────────────────────────────────

function SummaryMetric({
  label, value, sub, highlight,
}: { label: string; value: string; sub: string; highlight?: boolean }) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-xs font-medium uppercase tracking-wide" style={{ color: '#9CA3AF' }}>
        {label}
      </span>
      <span
        className="font-mono text-lg font-bold leading-tight"
        style={{ color: highlight ? '#16A34A' : '#1A1A2E' }}
      >
        {value}
      </span>
      <span className="text-xs" style={{ color: '#9CA3AF' }}>{sub}</span>
    </div>
  );
}

interface FieldCardProps {
  label:       string;
  helperText?: string;
  tooltip?:    string;
  children:    React.ReactNode;
}

function FieldCard({ label, helperText, tooltip, children }: FieldCardProps) {
  return (
    <div className="flex flex-col gap-1.5 rounded-lg border p-3" style={{ borderColor: '#E5E7EB' }}>
      <div className="flex items-center">
        <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
          {label}
        </label>
        {tooltip && <Tip text={tooltip} />}
      </div>
      {children}
      {helperText && (
        <p className="text-xs leading-relaxed" style={{ color: '#9CA3AF' }}>{helperText}</p>
      )}
    </div>
  );
}
