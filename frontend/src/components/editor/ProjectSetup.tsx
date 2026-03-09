/**
 * ProjectSetup — Step 1: Project Info
 *
 * Uses react-hook-form (mode: 'onBlur') for validation.
 * Every field change syncs to Zustand via updateConfig so the
 * live preview API fires automatically.
 *
 * Smart behaviours:
 *   State change  → auto-updates phases[0].costs.transfer_tax_pct
 *   Asset type change → shows an impact notice describing which fields
 *                       in Sections 2–4 will appear/disappear.
 */
import { useState } from 'react';
import { useForm, Controller } from 'react-hook-form';
import { useProjectStore }      from '../../store/projectStore';
import { useAuthStore, PLAN_LIMITS } from '../../store/authStore';
import { useUpgradeModalStore } from '../../store/upgradeModalStore';
import { STATE_TRANSFER_TAX }  from '../../types/defaults';
import type { AssetType, UserRole, DisplayUnits } from '../../types/project';

// ── Tooltip ──────────────────────────────────────────────────────────────

interface TooltipProps { text: string }

function Tooltip({ text }: TooltipProps) {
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
          {/* left arrow */}
          <span
            className="absolute -left-1 top-2.5 h-2 w-2 rotate-45"
            style={{ backgroundColor: '#1A1A2E' }}
          />
        </span>
      )}
    </span>
  );
}

// ── Field wrapper ─────────────────────────────────────────────────────────

interface FieldProps {
  label:       React.ReactNode;
  id:          string;
  required?:   boolean;
  tooltip?:    string;
  helperText?: string;
  error?:      string;
  children:    React.ReactNode;
  className?:  string;
}

function Field({ label, id, required, tooltip, helperText, error, children, className }: FieldProps) {
  return (
    <div className={`flex flex-col gap-1 ${className ?? ''}`}>
      {/* Label row */}
      <div className="flex items-center">
        <label htmlFor={id} className="flex items-center gap-1 text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
          {label}
        </label>
        {required && (
          <span className="ml-0.5 text-xs font-bold leading-none" style={{ color: '#DC2626' }} aria-hidden>
            *
          </span>
        )}
        {tooltip && <Tooltip text={tooltip} />}
      </div>
      {/* Input slot */}
      {children}
      {/* Feedback */}
      {error ? (
        <p className="flex items-center gap-1 text-xs" style={{ color: '#DC2626' }}>
          <span>⚠</span> {error}
        </p>
      ) : helperText ? (
        <p className="text-xs" style={{ color: '#9CA3AF' }}>{helperText}</p>
      ) : null}
    </div>
  );
}

// ── Shared input / select styles ──────────────────────────────────────────

function inputStyle(hasError: boolean): React.CSSProperties {
  return {
    borderColor: hasError ? '#DC2626' : '#E5E7EB',
    color:       '#1A1A2E',
  };
}

const inputCls = [
  'h-9 w-full rounded-md border bg-white px-3 text-sm',
  'focus:outline-none focus:ring-2',
].join(' ');

// ── Options ───────────────────────────────────────────────────────────────

const US_STATES_NAMED = [
  { code: 'AL', name: 'Alabama' },     { code: 'AK', name: 'Alaska' },
  { code: 'AZ', name: 'Arizona' },     { code: 'AR', name: 'Arkansas' },
  { code: 'CA', name: 'California' },  { code: 'CO', name: 'Colorado' },
  { code: 'CT', name: 'Connecticut' }, { code: 'DC', name: 'Washington DC' },
  { code: 'DE', name: 'Delaware' },    { code: 'FL', name: 'Florida' },
  { code: 'GA', name: 'Georgia' },     { code: 'HI', name: 'Hawaii' },
  { code: 'ID', name: 'Idaho' },       { code: 'IL', name: 'Illinois' },
  { code: 'IN', name: 'Indiana' },     { code: 'IA', name: 'Iowa' },
  { code: 'KS', name: 'Kansas' },      { code: 'KY', name: 'Kentucky' },
  { code: 'LA', name: 'Louisiana' },   { code: 'ME', name: 'Maine' },
  { code: 'MD', name: 'Maryland' },    { code: 'MA', name: 'Massachusetts' },
  { code: 'MI', name: 'Michigan' },    { code: 'MN', name: 'Minnesota' },
  { code: 'MS', name: 'Mississippi' }, { code: 'MO', name: 'Missouri' },
  { code: 'MT', name: 'Montana' },     { code: 'NE', name: 'Nebraska' },
  { code: 'NV', name: 'Nevada' },      { code: 'NH', name: 'New Hampshire' },
  { code: 'NJ', name: 'New Jersey' },  { code: 'NM', name: 'New Mexico' },
  { code: 'NY', name: 'New York' },    { code: 'NC', name: 'North Carolina' },
  { code: 'ND', name: 'North Dakota' },{ code: 'OH', name: 'Ohio' },
  { code: 'OK', name: 'Oklahoma' },    { code: 'OR', name: 'Oregon' },
  { code: 'PA', name: 'Pennsylvania' },{ code: 'RI', name: 'Rhode Island' },
  { code: 'SC', name: 'South Carolina'},{ code: 'SD', name: 'South Dakota' },
  { code: 'TN', name: 'Tennessee' },   { code: 'TX', name: 'Texas' },
  { code: 'UT', name: 'Utah' },        { code: 'VT', name: 'Vermont' },
  { code: 'VA', name: 'Virginia' },    { code: 'WA', name: 'Washington' },
  { code: 'WV', name: 'West Virginia'},{ code: 'WI', name: 'Wisconsin' },
  { code: 'WY', name: 'Wyoming' },
] as const;

const ASSET_OPTIONS: { value: AssetType; label: string }[] = [
  { value: 'condo',     label: 'Condo (For-Sale)' },
  { value: 'btr',       label: 'BTR / Apartments (Rental)' },
  { value: 'mixed_use', label: 'Mixed-Use (Condo + Retail)' },
  { value: 'townhome',  label: 'Townhomes / Low-Rise' },
];

const ROLE_OPTIONS: { value: UserRole; label: string; description: string }[] = [
  { value: 'developer',   label: 'Developer / Sponsor',    description: 'Full model — all 8 tabs including phase detail, waterfall, and sensitivity' },
  { value: 'lender',      label: 'Construction Lender',    description: 'Loan-focused tabs: draw schedule, coverage ratios, repayment, stress test' },
  { value: 'mezz',        label: 'Mezzanine / Debt Fund',  description: 'Capital stack, mezz coverage, waterfall position, sensitivity' },
  { value: 'lp',          label: 'LP Investor',            description: 'LP cash flows, IRR bridge, waterfall, J-curve — no operating detail' },
  { value: 'underwriter', label: 'Insurance Underwriter',  description: 'Insurable value, peak debt, construction timeline — minimal financial detail' },
];

const UNIT_OPTIONS: { value: DisplayUnits; label: string }[] = [
  { value: 'thousands', label: '$000s (Thousands) — recommended' },
  { value: 'millions',  label: '$MM (Millions)' },
];

// ── Tooltips ──────────────────────────────────────────────────────────────

const TOOLTIPS = {
  project_name:
    'This name appears on the Excel cover page and your saved projects dashboard. Choose a name that clearly identifies the site or development concept, e.g. "Riverside Tower Phase I" or "Oak Street BTR".',

  project_address:
    'Street address of the project site. Appears on the Excel cover page header. Does not affect any calculations.',

  city:
    'City where the project is located. Used for display on the cover page.',

  state:
    'Selecting your state automatically sets the default transfer tax rate in Section 4 (Costs). You can override the transfer tax in Section 4 if your local rate differs from the state default.\n\nExamples: TX = 0.00%, NY = 1.40%, PA = 2.00%, FL = 0.70%',

  asset_type:
    'Condo: Individual unit sales. Revenue comes from deposits and closings. Model includes pre-sale mechanics and deposit schedules.\n\nBTR/Apartments: Rental income only. Model builds NOI, stabilizes occupancy, and exits at a cap rate.\n\nMixed-Use: Condo or rental units combined with ground-floor retail or office, valued by cap rate.\n\nTownhome: Similar to condo but with lower GBA, lower hard costs, and typically no elevator or shared amenity core.',

  num_phases:
    'Large master-planned communities often deliver in 2–4 phases, each with its own timeline, cost stack, and financing. Each phase gets its own worksheet. For most projects, leave this at 1.',

  display_units:
    '$000s is the industry standard for development models. A $50M project is shown as "$50,000". Use $MM only for very large projects ($500M+) where $000s becomes unwieldy.',

  user_role:
    'Your role determines which Excel tabs are generated in the download.\n\nDeveloper: all tabs — full analysis.\nLender: draw schedule, debt coverage, repayment, stress test.\nMezz / Debt Fund: capital stack, mezz coverage, waterfall.\nLP Investor: LP returns, waterfall, J-curve — no construction detail.\nInsurance Underwriter: insurable value, peak debt, timeline.\n\nYou can change this and regenerate the model at any time.',

  model_start_date:
    'The first month column in your monthly cash flow model. This is the anchor for all other dates. Typically set to the month you expect to close on the land. All timelines (construction start, sales launch, closings) are expressed as offsets from this date.',
};

// ── Asset type impact notice ───────────────────────────────────────────────

const ASSET_IMPACT: Record<AssetType, { summary: string; shows: string; hides: string }> = {
  condo: {
    summary: 'For-sale condo model',
    shows:   'Price per SF, price appreciation, deposit structure, pre-sale threshold, sales commission, gap to closing',
    hides:   'Rent per month, vacancy rate, OpEx ratio, exit cap rate, stabilization period, hold period, permanent loan',
  },
  btr: {
    summary: 'Build-to-rent / apartments model',
    shows:   'Rent per month, rent appreciation, vacancy rate, OpEx ratio, exit cap rate, disposition cost, stabilization period, hold period, permanent loan',
    hides:   'Price per SF, deposit structure, pre-sale threshold, sales commission, gap to closing',
  },
  mixed_use: {
    summary: 'Mixed-use model (condo + retail)',
    shows:   'All condo fields, plus: retail SF, NNN rent per SF, retail cap rate',
    hides:   'BTR-specific fields (rent, stabilization, permanent loan)',
  },
  townhome: {
    summary: 'Townhome / low-rise model',
    shows:   'Same as condo: price per SF, deposit structure, pre-sale threshold, sales commission',
    hides:   'BTR-specific fields',
  },
};

// ── Form values ───────────────────────────────────────────────────────────

interface ProjectSetupValues {
  project_name:     string;
  project_address:  string;
  city:             string;
  state:            string;
  asset_type:       AssetType;
  num_phases:       number;
  display_units:    DisplayUnits;
  user_role:        UserRole;
  model_start_date: string;
}

// "YYYY-MM-DD" → "YYYY-MM"  for <input type="month">
const toMonth = (iso: string) => iso.slice(0, 7);
// "YYYY-MM"   → "YYYY-MM-01"
const fromMonth = (m: string) => `${m}-01`;

// ── Component ─────────────────────────────────────────────────────────────

export function ProjectSetup() {
  const { config, updateConfig } = useProjectStore();
  const plan        = useAuthStore((s) => s.plan);
  const maxPhases   = PLAN_LIMITS[plan].maxPhases;
  const openUpgrade = useUpgradeModalStore((s) => s.open);

  const {
    register,
    control,
    formState: { errors },
  } = useForm<ProjectSetupValues>({
    mode: 'onBlur',
    defaultValues: {
      project_name:     config.project_name,
      project_address:  config.project_address,
      city:             config.city,
      state:            config.state,
      asset_type:       config.asset_type,
      num_phases:       config.num_phases,
      display_units:    config.display_units,
      user_role:        config.user_role,
      model_start_date: toMonth(config.model_start_date),
    },
  });

  // Watched values for impact notices
  const [assetType, setAssetType] = useState<AssetType>(config.asset_type);
  const [prevState, setPrevState] = useState<string | null>(null);   // null = no state change yet
  const [prevAsset, setPrevAsset] = useState<AssetType | null>(null);

  // ── Smart state change handler ──────────────────────────────────────────
  function handleStateChange(code: string) {
    updateConfig('state', code);
    const tax = STATE_TRANSFER_TAX[code] ?? 0.005;
    updateConfig('phases.0.costs.transfer_tax_pct', tax);
    setPrevState(code);
  }

  // ── Smart asset type handler ─────────────────────────────────────────────
  function handleAssetTypeChange(type: AssetType) {
    setPrevAsset(config.asset_type);   // remember previous type
    updateConfig('asset_type', type);
    setAssetType(type);
    // Enable permanent loan for BTR
    if (type === 'btr') {
      updateConfig('phases.0.financing.permanent_loan.enabled', true);
    } else {
      updateConfig('phases.0.financing.permanent_loan.enabled', false);
    }
    // BTR: zero out transfer tax (no individual unit sales)
    if (type === 'btr') {
      updateConfig('phases.0.costs.transfer_tax_pct', 0);
      updateConfig('phases.0.costs.marketing_total', 250000);
    }
    // Switching back to condo from BTR — restore defaults
    if ((prevAsset === 'btr') && (type === 'condo' || type === 'townhome' || type === 'mixed_use')) {
      const tax = STATE_TRANSFER_TAX[config.state] ?? 0.005;
      updateConfig('phases.0.costs.transfer_tax_pct', tax);
    }
  }

  return (
    <div className="flex flex-col gap-8">

      {/* ── Project identity ──────────────────────────────────────────── */}
      <section>
        <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Project Identity
        </h2>
        <div className="grid grid-cols-2 gap-x-6 gap-y-4">

          <Field
            label="Project Name" id="project_name" required
            tooltip={TOOLTIPS.project_name}
            helperText="Give your project a name you'll recognize on the dashboard"
            error={errors.project_name?.message}
            className="col-span-2"
          >
            <input
              id="project_name"
              type="text"
              maxLength={100}
              placeholder="e.g. Riverside Tower Phase I"
              className={inputCls}
              style={inputStyle(!!errors.project_name)}
              {...register('project_name', {
                required:  'Project name is required',
                maxLength: { value: 100, message: 'Maximum 100 characters' },
                onChange:  (e) => updateConfig('project_name', e.target.value),
              })}
            />
          </Field>

          <Field
            label="Street Address" id="project_address" required
            tooltip={TOOLTIPS.project_address}
            helperText="Street address of the project site"
            error={errors.project_address?.message}
          >
            <input
              id="project_address"
              type="text"
              placeholder="123 Main Street"
              className={inputCls}
              style={inputStyle(!!errors.project_address)}
              {...register('project_address', {
                required: 'Street address is required',
                onChange: (e) => updateConfig('project_address', e.target.value),
              })}
            />
          </Field>

          <Field
            label="City" id="city" required
            tooltip={TOOLTIPS.city}
            helperText="City where the project is located"
            error={errors.city?.message}
          >
            <input
              id="city"
              type="text"
              placeholder="Austin"
              className={inputCls}
              style={inputStyle(!!errors.city)}
              {...register('city', {
                required: 'City is required',
                onChange: (e) => updateConfig('city', e.target.value),
              })}
            />
          </Field>

          <Field
            label="State" id="state" required
            tooltip={TOOLTIPS.state}
            helperText="Affects transfer tax and regulatory defaults"
            error={errors.state?.message}
          >
            <Controller
              name="state"
              control={control}
              rules={{ required: 'State is required' }}
              render={({ field }) => (
                <select
                  id="state"
                  className={inputCls}
                  style={inputStyle(!!errors.state)}
                  value={field.value}
                  onBlur={field.onBlur}
                  onChange={(e) => {
                    field.onChange(e);
                    handleStateChange(e.target.value);
                  }}
                >
                  {US_STATES_NAMED.map((s) => (
                    <option key={s.code} value={s.code}>{s.code} — {s.name}</option>
                  ))}
                </select>
              )}
            />
          </Field>

          {/* Transfer tax update notice */}
          {prevState !== null && (
            <div
              className="col-span-2 flex items-center gap-2 rounded-lg px-3 py-2 text-xs"
              style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}
            >
              <span>ℹ</span>
              Transfer tax in Section 4 (Costs) auto-updated to{' '}
              <strong>
                {((STATE_TRANSFER_TAX[prevState] ?? 0.005) * 100).toFixed(2)}%
              </strong>{' '}
              for {prevState}.
            </div>
          )}

        </div>
      </section>

      {/* ── Asset type ──────────────────────────────────────────────────── */}
      <section>
        <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Asset Type
        </h2>

        <Field
          label="Asset Type" id="asset_type" required
          tooltip={TOOLTIPS.asset_type}
          helperText="Controls revenue model, deposit structure, and which Excel tabs are generated"
          error={errors.asset_type?.message}
        >
          <Controller
            name="asset_type"
            control={control}
            rules={{ required: 'Asset type is required' }}
            render={({ field }) => (
              <div className="grid grid-cols-2 gap-3">
                {ASSET_OPTIONS.map((opt) => {
                  const isSelected  = field.value === opt.value;
                  const requiresPro = opt.value !== 'condo';
                  const locked      = requiresPro && plan === 'free';
                  return (
                    <button
                      key={opt.value}
                      type="button"
                      onClick={() => {
                        if (locked) { openUpgrade(`${opt.label} asset type`); return; }
                        field.onChange(opt.value);
                        handleAssetTypeChange(opt.value);
                      }}
                      className="relative flex flex-col items-start rounded-lg border px-4 py-3 text-left transition-colors"
                      style={{
                        borderColor:     isSelected ? '#1F4981' : '#E5E7EB',
                        backgroundColor: isSelected ? '#EEF2F9' : locked ? '#FAFAFA' : '#FFFFFF',
                        borderWidth:     isSelected ? '2px' : '1px',
                        opacity:         locked ? 0.75 : 1,
                      }}
                    >
                      <span className="flex items-center gap-1.5 text-sm font-semibold" style={{ color: isSelected ? '#1F4981' : '#1A1A2E' }}>
                        {opt.label}
                        {locked && (
                          <span
                            className="rounded-full px-1.5 py-0.5 text-xs font-bold"
                            style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
                          >
                            Pro
                          </span>
                        )}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          />
        </Field>

        {/* Asset type impact notice — shown after user makes a selection */}
        {prevAsset !== null && (
          <div
            className="mt-3 rounded-lg border px-4 py-3"
            style={{ backgroundColor: '#F8F9FA', borderColor: '#E5E7EB' }}
          >
            <p className="mb-1.5 text-xs font-semibold" style={{ color: '#374151' }}>
              {ASSET_IMPACT[assetType].summary}
            </p>
            <p className="text-xs" style={{ color: '#6B7280' }}>
              <span className="font-medium" style={{ color: '#16A34A' }}>Visible fields: </span>
              {ASSET_IMPACT[assetType].shows}.
            </p>
            <p className="mt-1 text-xs" style={{ color: '#6B7280' }}>
              <span className="font-medium" style={{ color: '#9CA3AF' }}>Hidden fields: </span>
              {ASSET_IMPACT[assetType].hides}.
            </p>
          </div>
        )}
      </section>

      {/* ── Model configuration ──────────────────────────────────────────── */}
      <section>
        <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Model Configuration
        </h2>

        <div className="grid grid-cols-2 gap-x-6 gap-y-4">

          <Field
            label="Model Start Date" id="model_start_date" required
            tooltip={TOOLTIPS.model_start_date}
            helperText="First month column in the model timeline — typically the land close month"
            error={errors.model_start_date?.message}
          >
            <Controller
              name="model_start_date"
              control={control}
              rules={{
                required: 'Start date is required',
                validate: (v) => {
                  const year = parseInt(v.slice(0, 4), 10);
                  if (year < 2020) return 'Must be January 2020 or later';
                  return true;
                },
              }}
              render={({ field }) => (
                <input
                  id="model_start_date"
                  type="month"
                  min="2020-01"
                  className={inputCls}
                  style={inputStyle(!!errors.model_start_date)}
                  value={field.value}
                  onBlur={field.onBlur}
                  onChange={(e) => {
                    field.onChange(e.target.value);
                    updateConfig('model_start_date', fromMonth(e.target.value));
                  }}
                />
              )}
            />
          </Field>

          <Field
            label={
              <span className="flex items-center gap-1.5">
                Number of Phases
                {plan === 'free' && (
                  <span
                    className="rounded-full px-1.5 py-0.5 text-xs font-bold"
                    style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
                  >
                    Pro for 2+
                  </span>
                )}
              </span>
            }
            id="num_phases"
            tooltip={TOOLTIPS.num_phases}
            helperText={plan === 'free' ? 'Free plan: 1 phase only. Upgrade for up to 4 phases.' : '1–4 phases • Most projects are single-phase'}
            error={errors.num_phases?.message}
          >
            <input
              id="num_phases"
              type="number"
              min={1}
              max={maxPhases}
              className={inputCls}
              style={inputStyle(!!errors.num_phases)}
              {...register('num_phases', {
                required:  'Number of phases is required',
                valueAsNumber: true,
                min:       { value: 1, message: 'Minimum 1 phase' },
                max:       { value: maxPhases, message: `Maximum ${maxPhases} phase${maxPhases > 1 ? 's' : ''} on your plan` },
                onChange:  (e) => {
                  const val = Number(e.target.value);
                  if (plan === 'free' && val > 1) { openUpgrade('multi-phase projects'); return; }
                  updateConfig('num_phases', val);
                },
              })}
            />
          </Field>

          <Field
            label="Display Units" id="display_units"
            tooltip={TOOLTIPS.display_units}
            helperText="How dollar values appear in the Excel output"
            error={errors.display_units?.message}
          >
            <Controller
              name="display_units"
              control={control}
              render={({ field }) => (
                <select
                  id="display_units"
                  className={inputCls}
                  style={inputStyle(!!errors.display_units)}
                  value={field.value}
                  onBlur={field.onBlur}
                  onChange={(e) => {
                    field.onChange(e);
                    updateConfig('display_units', e.target.value as DisplayUnits);
                  }}
                >
                  {UNIT_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              )}
            />
          </Field>

        </div>
      </section>

      {/* ── User role ─────────────────────────────────────────────────────── */}
      <section>
        <h2 className="mb-1 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Your Role
        </h2>
        <p className="mb-4 text-xs" style={{ color: '#6B7280' }}>
          Controls which Excel tabs are generated.{' '}
          <Tooltip text={TOOLTIPS.user_role} />
          {' '}You can change this before each download.
        </p>

        <Controller
          name="user_role"
          control={control}
          render={({ field }) => (
            <div className="flex flex-col gap-2">
              {ROLE_OPTIONS.map((opt) => {
                const isSelected = field.value === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => {
                      field.onChange(opt.value);
                      updateConfig('user_role', opt.value as UserRole);
                    }}
                    className="flex items-start gap-3 rounded-lg border px-4 py-3 text-left transition-colors"
                    style={{
                      borderColor:     isSelected ? '#1F4981' : '#E5E7EB',
                      backgroundColor: isSelected ? '#EEF2F9' : '#FFFFFF',
                      borderWidth:     isSelected ? '2px' : '1px',
                    }}
                  >
                    {/* Radio dot */}
                    <div
                      className="mt-0.5 flex h-4 w-4 flex-shrink-0 items-center justify-center rounded-full border-2"
                      style={{
                        borderColor: isSelected ? '#1F4981' : '#D1D5DB',
                        backgroundColor: isSelected ? '#1F4981' : 'transparent',
                      }}
                    >
                      {isSelected && <div className="h-1.5 w-1.5 rounded-full bg-white" />}
                    </div>
                    <div className="min-w-0">
                      <p className="text-sm font-semibold" style={{ color: isSelected ? '#1F4981' : '#1A1A2E' }}>
                        {opt.label}
                      </p>
                      <p className="mt-0.5 text-xs" style={{ color: '#6B7280' }}>
                        {opt.description}
                      </p>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        />
      </section>

      {/* ── Required fields note ─────────────────────────────────────────── */}
      <p className="text-xs" style={{ color: '#9CA3AF' }}>
        <span style={{ color: '#DC2626' }}>*</span> Required fields
      </p>

    </div>
  );
}
