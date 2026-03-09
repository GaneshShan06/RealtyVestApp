/**
 * SensitivitySettings — Step 7: Sensitivity Analysis
 *
 * Fields (per UI_DEFAULTS_VALIDATION.md §7):
 *   X-Axis Variable · X-Axis Values (5)
 *   Y-Axis Variable · Y-Axis Values (5)
 *   Output Metric
 *
 * Smart default: when user picks a variable, auto-populate 5 values
 * as base_case × [0.85, 0.925, 1.0, 1.075, 1.15] (±15% around base).
 */
import { useState }        from 'react';
import { useProjectStore } from '../../store/projectStore';
import { Select, NumberInput } from '../ui';
import type { SensitivityVariable, SensitivityMetric } from '../../types/project';
import {
  SENSITIVITY_VARIABLE_LABELS,
  SENSITIVITY_METRIC_LABELS,
  makeSensitivityRange,
  getBaseValueForVariable,
} from '../../types/defaults';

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

function F({ label, id, tip, helper, error, children }: {
  label: string; id: string; tip?: string; helper?: string;
  error?: string; children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center">
        <label htmlFor={id} className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
          {label}
        </label>
        {tip && <Tip text={tip} />}
      </div>
      {children}
      {error
        ? <p className="text-xs" style={{ color: '#DC2626' }}>⚠ {error}</p>
        : helper
          ? <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>
          : null}
    </div>
  );
}

// ── Format a sensitivity value for display ────────────────────────────────

const PCT_VARS: SensitivityVariable[] = [
  'soft_cost_pct', 'exit_cap_rate', 'construction_loan_rate',
  'construction_loan_ltc', 'developer_fee_pct', 'sales_commission_pct',
];

function fmtVal(v: number, variable: SensitivityVariable): string {
  if (PCT_VARS.includes(variable)) return `${(v * 100).toFixed(1)}%`;
  if (variable === 'land_cost') return `$${(v / 1000).toFixed(0)}K`;
  return v.toLocaleString('en-US', { maximumFractionDigits: 0 });
}

// ── Options ───────────────────────────────────────────────────────────────

const VAR_OPTIONS = Object.entries(SENSITIVITY_VARIABLE_LABELS).map(([v, l]) => ({
  value: v as SensitivityVariable, label: l,
}));

const METRIC_OPTIONS = Object.entries(SENSITIVITY_METRIC_LABELS).map(([v, l]) => ({
  value: v as SensitivityMetric, label: l,
}));

// ── Component ─────────────────────────────────────────────────────────────

export function SensitivitySettings() {
  const { config, updateConfig } = useProjectStore();
  const sens = config.sensitivity;
  const base = 'sensitivity';

  const xEqY = sens.x_variable === sens.y_variable;

  function rangeErr(vals: number[]): string | undefined {
    const hasDupe      = new Set(vals).size < vals.length;
    const notAscending = vals.some((v, i) => i > 0 && v <= vals[i - 1]);
    if (hasDupe || notAscending) return 'Values must be strictly ascending with no duplicates';
    return undefined;
  }
  const xRangeErr = rangeErr(sens.x_range);
  const yRangeErr = rangeErr(sens.y_range);

  function handleXVar(v: SensitivityVariable) {
    updateConfig(`${base}.x_variable`, v);
    updateConfig(`${base}.x_range`, makeSensitivityRange(getBaseValueForVariable(v, config)));
  }

  function handleYVar(v: SensitivityVariable) {
    updateConfig(`${base}.y_variable`, v);
    updateConfig(`${base}.y_range`, makeSensitivityRange(getBaseValueForVariable(v, config)));
  }

  function updateRange(axis: 'x' | 'y', idx: number, val: number) {
    const key  = `${base}.${axis}_range`;
    const prev = axis === 'x' ? sens.x_range : sens.y_range;
    const next = [...prev];
    next[idx]  = val;
    updateConfig(key, next);
  }

  function resetRange(axis: 'x' | 'y') {
    const v    = axis === 'x' ? sens.x_variable : sens.y_variable;
    const base_ = `${base}.${axis}_range`;
    updateConfig(base_, makeSensitivityRange(getBaseValueForVariable(v, config)));
  }

  return (
    <div className="flex flex-col gap-6">

      {/* Explainer */}
      <div className="rounded-lg border px-4 py-3 text-sm"
        style={{ backgroundColor: '#EEF2F9', borderColor: '#C7D7EF', color: '#1F4981' }}>
        The sensitivity table in the Excel model shows how the output metric changes across all 25 combinations
        of two input variables. Values auto-populate at ±15% around your base case — edit individually if needed.
      </div>

      {/* Variable & metric selection */}
      <div className="grid grid-cols-3 gap-x-6 gap-y-4">
        <F label="X-Axis Variable" id="sx-var"
          tip="Variable that changes across COLUMNS (left → right) in the 5×5 table.\n\nBest practice: put the variable you're most uncertain about on the X-axis."
          helper="Variable across table columns"
          error={xEqY ? 'X and Y variables must be different' : undefined}
        >
          <Select id="sx-var" value={sens.x_variable}
            onChange={handleXVar} options={VAR_OPTIONS} />
        </F>

        <F label="Y-Axis Variable" id="sy-var"
          tip="Variable that changes across ROWS (top → bottom) in the 5×5 table.\n\nMust differ from the X-axis variable."
          helper="Variable across table rows"
          error={xEqY ? 'Must differ from X-axis' : undefined}
        >
          <Select id="sy-var" value={sens.y_variable}
            onChange={handleYVar} options={VAR_OPTIONS} />
        </F>

        <F label="Output Metric" id="s-metric"
          tip="The metric calculated and displayed in each cell of the 5×5 table.\n\nLevered IRR is the most common. Use Profit Margin for a quick sanity-check."
          helper="Value shown in each table cell"
        >
          <Select id="s-metric" value={sens.output_metric}
            onChange={(v) => updateConfig(`${base}.output_metric`, v as SensitivityMetric)}
            options={METRIC_OPTIONS}
          />
        </F>
      </div>

      {/* X-Axis value inputs */}
      <AxisInputs
        label={`X-Axis Values — ${SENSITIVITY_VARIABLE_LABELS[sens.x_variable]}`}
        values={sens.x_range}
        variable={sens.x_variable}
        onUpdate={(i, v) => updateRange('x', i, v)}
        onReset={() => resetRange('x')}
        error={xRangeErr}
      />

      {/* Y-Axis value inputs */}
      <AxisInputs
        label={`Y-Axis Values — ${SENSITIVITY_VARIABLE_LABELS[sens.y_variable]}`}
        values={sens.y_range}
        variable={sens.y_variable}
        onUpdate={(i, v) => updateRange('y', i, v)}
        onReset={() => resetRange('y')}
        error={yRangeErr}
      />

      {/* Preview matrix */}
      <div>
        <p className="mb-2 text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
          Table Preview — {SENSITIVITY_METRIC_LABELS[sens.output_metric]}
        </p>
        <div className="overflow-x-auto rounded-lg border" style={{ borderColor: '#E5E7EB' }}>
          <table className="w-full text-xs">
            <thead>
              <tr style={{ backgroundColor: '#1F4981' }}>
                <th className="px-2 py-1.5 text-left font-medium text-white" style={{ fontSize: '10px' }}>
                  Y \ X
                </th>
                {sens.x_range.map((x, xi) => (
                  <th key={xi} className="px-2 py-1.5 text-right font-medium text-white"
                    style={{ fontSize: '10px', backgroundColor: xi === 2 ? '#152F54' : undefined }}>
                    {fmtVal(x, sens.x_variable)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sens.y_range.map((y, yi) => (
                <tr key={yi} style={{ backgroundColor: yi % 2 === 0 ? '#FFFFFF' : '#F8F9FA' }}>
                  <td className="px-2 py-1.5 font-medium"
                    style={{ color: '#1F4981', fontSize: '10px', backgroundColor: yi === 2 ? '#EEF2F9' : undefined }}>
                    {fmtVal(y, sens.y_variable)}
                  </td>
                  {sens.x_range.map((_, xi) => (
                    <td key={xi} className="px-2 py-1.5 text-right font-mono"
                      style={{
                        color:           '#9CA3AF',
                        fontSize:        '10px',
                        backgroundColor: yi === 2 && xi === 2 ? '#DBEAFE' : undefined,
                      }}>
                      —
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-1 text-xs" style={{ color: '#9CA3AF' }}>
          Actual values computed by the Excel engine at download time. Centre cell (base case) highlighted in blue.
        </p>
      </div>
    </div>
  );
}

// ── AxisInputs ────────────────────────────────────────────────────────────

function AxisInputs({
  label, values, variable, onUpdate, onReset, error,
}: {
  label: string;
  values: number[];
  variable: SensitivityVariable;
  onUpdate: (i: number, v: number) => void;
  onReset: () => void;
  error?: string;
}) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>{label}</p>
        <button className="text-xs hover:underline" style={{ color: '#1F4981' }} onClick={onReset}>
          Reset to ±15%
        </button>
      </div>
      <p className="mb-3 text-xs" style={{ color: '#9CA3AF' }}>
        5 values to test — your base case (Value 3) should be in the centre.
      </p>
      <div className="grid grid-cols-5 gap-2">
        {values.map((val, i) => (
          <div key={i} className="flex flex-col gap-1">
            <label className="text-center text-xs font-semibold uppercase tracking-wide"
              style={{ color: i === 2 ? '#1F4981' : '#374151' }}>
              {i === 2 ? 'Base' : `Val ${i + 1}`}
            </label>
            <NumberInput
              id={`sv-${label.slice(0, 2)}-${i}`}
              value={val}
              onChange={(v) => onUpdate(i, v)}
              step={0.01}
            />
            <p className="text-center font-mono text-xs" style={{ color: '#9CA3AF' }}>
              {fmtVal(val, variable)}
            </p>
          </div>
        ))}
      </div>
      {error && <p className="mt-2 text-xs" style={{ color: '#DC2626' }}>⚠ {error}</p>}
    </div>
  );
}
