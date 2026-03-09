import { useProjectStore } from '../../store/projectStore';
import { FormField, NumberInput, PercentInput, Select, DollarInput } from '../ui';
import type { UnitMix, UnitTypeEnum, DepositStructure } from '../../types/project';

const UNIT_TYPE_OPTIONS: { value: UnitTypeEnum; label: string }[] = [
  { value: 'studio',    label: 'Studio' },
  { value: '1br',       label: '1 Bedroom' },
  { value: '2br',       label: '2 Bedrooms' },
  { value: '3br',       label: '3 Bedrooms' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'custom',    label: 'Custom' },
];

function emptyUnit(type: UnitTypeEnum): UnitMix {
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

function emptyDeposit(num: number): DepositStructure {
  return { deposit_num: num, pct_of_price: 0.05, months_after_sale: (num - 1) * 6 };
}

export function Section2_UnitMix() {
  const { config, updateConfig } = useProjectStore();
  const phase     = config.phases[0];
  const unitMix   = phase.unit_mix;
  const deposits  = phase.deposit_structure;
  const isCondo   = config.asset_type === 'condo' || config.asset_type === 'townhome';
  const isBtr     = config.asset_type === 'btr';

  function addUnit() {
    const newMix = [...unitMix, emptyUnit('custom')];
    updateConfig('phases.0.unit_mix', newMix);
  }

  function removeUnit(idx: number) {
    const newMix = unitMix.filter((_, i) => i !== idx);
    updateConfig('phases.0.unit_mix', newMix);
  }

  function addDeposit() {
    const newDep = [...deposits, emptyDeposit(deposits.length + 1)];
    updateConfig('phases.0.deposit_structure', newDep);
  }

  function removeDeposit(idx: number) {
    const newDep = deposits.filter((_, i) => i !== idx).map((d, i) => ({ ...d, deposit_num: i + 1 }));
    updateConfig('phases.0.deposit_structure', newDep);
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Unit mix table */}
      <div>
        <div className="mb-2 flex items-center justify-between">
          <h4 className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>Unit Types</h4>
          {unitMix.length < 6 && (
            <button
              onClick={addUnit}
              className="rounded-md px-3 py-1 text-xs font-medium transition-colors"
              style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}
            >
              + Add Type
            </button>
          )}
        </div>

        <div className="overflow-x-auto rounded-lg border" style={{ borderColor: '#E5E7EB' }}>
          <table className="w-full text-sm">
            <thead>
              <tr style={{ backgroundColor: '#F8F9FA' }}>
                <th className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide" style={{ color: '#6B7280' }}>Type</th>
                <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide" style={{ color: '#6B7280' }}>Count</th>
                <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide" style={{ color: '#6B7280' }}>Avg SF</th>
                {isCondo && <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide" style={{ color: '#6B7280' }}>$/SF</th>}
                {isBtr   && <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide" style={{ color: '#6B7280' }}>Rent/mo</th>}
                <th className="w-10 px-2 py-2" />
              </tr>
            </thead>
            <tbody>
              {unitMix.map((unit, idx) => (
                <tr key={idx} className={idx % 2 === 1 ? '' : ''} style={{ borderTop: '1px solid #F3F4F6' }}>
                  <td className="px-2 py-1.5">
                    <Select
                      value={unit.type}
                      onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.type`, v as UnitTypeEnum)}
                      options={UNIT_TYPE_OPTIONS}
                      className="w-28"
                    />
                  </td>
                  <td className="px-2 py-1.5">
                    <NumberInput
                      value={unit.count}
                      onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.count`, v)}
                      min={1} max={500} step={1}
                      className="w-20 text-right"
                    />
                  </td>
                  <td className="px-2 py-1.5">
                    <NumberInput
                      value={unit.avg_sf}
                      onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.avg_sf`, v)}
                      min={200} max={5000} step={10}
                      suffix="SF"
                      className="w-24"
                    />
                  </td>
                  {isCondo && (
                    <td className="px-2 py-1.5">
                      <NumberInput
                        value={unit.base_price_per_sf}
                        onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.base_price_per_sf`, v)}
                        min={100} max={3000} step={10}
                        prefix="$"
                        className="w-24"
                      />
                    </td>
                  )}
                  {isBtr && (
                    <td className="px-2 py-1.5">
                      <DollarInput
                        value={unit.base_rent_per_mo}
                        onChange={(v) => updateConfig(`phases.0.unit_mix.${idx}.base_rent_per_mo`, v)}
                        min={500} max={20000} step={50}
                        className="w-28"
                      />
                    </td>
                  )}
                  <td className="px-2 py-1.5 text-center">
                    {unitMix.length > 1 && (
                      <button
                        onClick={() => removeUnit(idx)}
                        className="rounded p-1 text-xs"
                        style={{ color: '#9CA3AF' }}
                        title="Remove"
                      >
                        ✕
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr style={{ backgroundColor: '#F8F9FA', borderTop: '1px solid #E5E7EB' }}>
                <td className="px-3 py-2 text-xs font-semibold" style={{ color: '#374151' }}>Total</td>
                <td className="px-3 py-2 text-right text-xs font-semibold" style={{ color: '#1F4981' }}>
                  {unitMix.reduce((s, u) => s + u.count, 0)} units
                </td>
                <td colSpan={isCondo || isBtr ? 3 : 2} />
              </tr>
            </tfoot>
          </table>
        </div>
        <p className="mt-1.5 text-xs" style={{ color: '#9CA3AF' }}>
          Typical: 50–250 units • More unit types improves pricing accuracy
        </p>
      </div>

      {/* Deposit structure (condo/townhome only) */}
      {isCondo && (
        <div>
          <div className="mb-2 flex items-center justify-between">
            <div>
              <h4 className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>Deposit Structure</h4>
              <p className="text-xs" style={{ color: '#9CA3AF' }}>
                Tranches paid by buyer from signing through closing. Total should be ~15–25%.
              </p>
            </div>
            {deposits.length < 5 && (
              <button
                onClick={addDeposit}
                className="rounded-md px-3 py-1 text-xs font-medium"
                style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}
              >
                + Add Tranche
              </button>
            )}
          </div>

          <div className="flex flex-col gap-2">
            {deposits.map((dep, idx) => (
              <div key={idx} className="flex items-center gap-3 rounded-lg border px-3 py-2" style={{ borderColor: '#E5E7EB' }}>
                <span className="w-20 text-xs font-medium" style={{ color: '#6B7280' }}>
                  Deposit {dep.deposit_num}
                </span>
                <FormField label="% of Price" id={`dep-pct-${idx}`} className="flex-1">
                  <PercentInput
                    id={`dep-pct-${idx}`}
                    value={dep.pct_of_price}
                    onChange={(v) => updateConfig(`phases.0.deposit_structure.${idx}.pct_of_price`, v)}
                    max={0.30}
                  />
                </FormField>
                <FormField label="Months After Sale" id={`dep-mo-${idx}`} className="flex-1">
                  <NumberInput
                    id={`dep-mo-${idx}`}
                    value={dep.months_after_sale}
                    onChange={(v) => updateConfig(`phases.0.deposit_structure.${idx}.months_after_sale`, v)}
                    min={0} max={36} step={1} suffix="mo"
                  />
                </FormField>
                {deposits.length > 1 && (
                  <button onClick={() => removeDeposit(idx)} className="text-xs" style={{ color: '#9CA3AF' }}>
                    ✕
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="mt-2 flex items-center justify-between rounded-md px-3 py-1.5"
            style={{ backgroundColor: '#F8F9FA' }}>
            <span className="text-xs font-medium" style={{ color: '#374151' }}>Total Deposit</span>
            <span className="text-xs font-semibold font-mono" style={{ color: '#1F4981' }}>
              {(deposits.reduce((s, d) => s + d.pct_of_price, 0) * 100).toFixed(1)}%
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
