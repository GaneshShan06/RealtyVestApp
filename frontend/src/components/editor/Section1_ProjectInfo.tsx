import { useProjectStore } from '../../store/projectStore';
import { FormField, TextInput, Select } from '../ui';
import type { AssetType, UserRole, DisplayUnits } from '../../types/project';
import { US_STATES, ROLE_INFO, STATE_TRANSFER_TAX } from '../../types/defaults';

const ASSET_OPTIONS: { value: AssetType; label: string }[] = [
  { value: 'condo',     label: 'For-Sale Condominiums' },
  { value: 'btr',       label: 'Build-to-Rent / Apartments' },
  { value: 'mixed_use', label: 'Mixed-Use (Condo + Retail)' },
  { value: 'townhome',  label: 'Townhomes / Low-Rise' },
];

const ROLE_OPTIONS: { value: UserRole; label: string }[] = [
  { value: 'developer',    label: 'Developer / Sponsor' },
  { value: 'lender',       label: 'Construction Lender' },
  { value: 'mezz',         label: 'Mezzanine / Debt Fund' },
  { value: 'lp',           label: 'LP Investor' },
  { value: 'underwriter',  label: 'Insurance Underwriter' },
];

const UNIT_OPTIONS: { value: DisplayUnits; label: string }[] = [
  { value: 'thousands', label: 'Thousands ($000s)' },
  { value: 'millions',  label: 'Millions ($MM)' },
];

const STATE_OPTIONS = US_STATES.map((s) => ({ value: s, label: s }));

export function Section1_ProjectInfo() {
  const { config, updateConfig } = useProjectStore();

  return (
    <div className="flex flex-col gap-6">
      {/* Project identity */}
      <div className="grid grid-cols-2 gap-4">
        <FormField
          label="Project Name"
          id="proj-name"
          required
          className="col-span-2"
          helperText="Name that will appear on the Excel cover page."
        >
          <TextInput
            id="proj-name"
            value={config.project_name}
            onChange={(v) => updateConfig('project_name', v)}
            maxLength={100}
            placeholder="e.g. Riverside Tower"
          />
        </FormField>

        <FormField label="Street Address" id="proj-addr" helperText="Optional — appears on cover page.">
          <TextInput
            id="proj-addr"
            value={config.project_address}
            onChange={(v) => updateConfig('project_address', v)}
            placeholder="123 Main St"
          />
        </FormField>

        <FormField label="City" id="proj-city">
          <TextInput
            id="proj-city"
            value={config.city}
            onChange={(v) => updateConfig('city', v)}
            placeholder="Austin"
          />
        </FormField>

        <FormField label="State" id="proj-state" helperText="Sets default transfer tax rate.">
          <Select
            id="proj-state"
            value={config.state}
            onChange={(v) => {
              updateConfig('state', v);
              // Smart default: auto-update transfer tax when state changes
              const tax = STATE_TRANSFER_TAX[v] ?? 0.001;
              updateConfig('phases.0.costs.transfer_tax_pct', tax);
            }}
            options={STATE_OPTIONS}
          />
        </FormField>

        <FormField label="Asset Type" id="proj-asset" helperText="Controls which fields and Excel tabs appear.">
          <Select
            id="proj-asset"
            value={config.asset_type}
            onChange={(v) => updateConfig('asset_type', v as AssetType)}
            options={ASSET_OPTIONS}
          />
        </FormField>
      </div>

      {/* Role & display */}
      <div className="grid grid-cols-2 gap-4">
        <FormField
          label="Your Role"
          id="proj-role"
          helperText={ROLE_INFO[config.user_role]?.description ?? 'Controls which Excel tabs are generated.'}
        >
          <Select
            id="proj-role"
            value={config.user_role}
            onChange={(v) => updateConfig('user_role', v as UserRole)}
            options={ROLE_OPTIONS}
          />
        </FormField>

        <FormField label="Display Units" id="proj-units" helperText="How dollar values appear in the model.">
          <Select
            id="proj-units"
            value={config.display_units}
            onChange={(v) => updateConfig('display_units', v as DisplayUnits)}
            options={UNIT_OPTIONS}
          />
        </FormField>
      </div>

      {/* Role description */}
      {ROLE_INFO[config.user_role] && (
        <div className="rounded-lg px-4 py-3 text-sm" style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}>
          <strong>{ROLE_INFO[config.user_role].label}</strong> — {ROLE_INFO[config.user_role].description}
          <br />
          <span className="text-xs" style={{ color: '#6B7280' }}>
            Excel tabs: {ROLE_INFO[config.user_role].tabs}
          </span>
        </div>
      )}
    </div>
  );
}
