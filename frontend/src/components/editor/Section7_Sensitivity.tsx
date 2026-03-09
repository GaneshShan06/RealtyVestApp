/**
 * Section7_Sensitivity — Step 7: Sensitivity Analysis
 *
 * Configures the 5×5 sensitivity table in the Excel output.
 * User picks two variables (X and Y axes) and an output metric.
 * Ranges auto-populate at ±15% around the base case.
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

// ── Field wrapper ─────────────────────────────────────────────────────────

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
      {error ? (
        <p className="flex items-center gap-1 text-xs" style={{ color: '#DC2626' }}>
          <span>⚠</span> {error}
        </p>
      ) : helper ? (
        <p className="text-xs" style={{ color: '#9CA3AF' }}>{helper}</p>
      ) : null}
    </div>
  );
}

// ── Format a sensitivity value for display ────────────────────────────────

function fmtSensVal(val: number, variable: SensitivityVariable): string {
  // Percentage variables (stored as decimals 0.0–1.0)
  const pctVars: SensitivityVariable[] = [
    'soft_cost_pct', 'exit_cap_rate', 'construction_loan_rate', 'construction_loan_ltc', 'developer_fee_pct', 'sales_commission_pct',
  ];
  if (pctVars.includes(variable)) {
    return `${(val * 100).toFixed(1)}%`;
  }
  // Dollar variables
  if (variable === 'land_cost') return `$${(val / 1000).toFixed(0)}K`;
  // Per-SF or per-month numbers
  return val.toLocaleString('en-US', { maximumFractionDigits: 0 });
}

// ── Main component ────────────────────────────────────────────────────────

const VAR_OPTIONS = Object.entries(SENSITIVITY_VARIABLE_LABELS).map(([value, label]) => ({
  value: value as SensitivityVariable,
  label,
}));

const METRIC_OPTIONS = Object.entries(SENSITIVITY_METRIC_LABELS).map(([value, label]) => ({
  value: value as SensitivityMetric,
  label,
}));

export function Section7_Sensitivity() {
  const { config, updateConfig } = useProjectStore();
  const sens = config.sensitivity;
  const base = 'sensitivity';

  const xEqY = sens.x_variable === sens.y_variable;

  function handleXVarChange(v: SensitivityVariable) {
    updateConfig(`${base}.x_variable`, v);
    updateConfig(`${base}.x_range`, makeSensitivityRange(getBaseValueForVariable(v, config)));
  }

  function handleYVarChange(v: SensitivityVariable) {
    updateConfig(`${base}.y_variable`, v);
    updateConfig(`${base}.y_range`, makeSensitivityRange(getBaseValueForVariable(v, config)));
  }

  return (
    <div className="flex flex-col gap-6">

      {/* Explainer */}
      <div className="rounded-lg border px-4 py-3 text-sm" style={{ backgroundColor: '#EEF2F9', borderColor: '#C7D7EF', color: '#1F4981' }}>
        The sensitivity table in the Excel model shows how the output metric changes across all 25 combinations of two input variables.
        Values auto-populate at ±15% around your base case — edit them manually if needed.
      </div>

      {/* Variable selection */}
      <div className="grid grid-cols-3 gap-x-6 gap-y-4">
        <F label="X-Axis Variable" id="sens-x"
          tip={`The variable that changes across COLUMNS (left to right) in the 5×5 sensitivity table.\n\nBest practice: put the variable you are most uncertain about on the X-axis.`}
          helper="Variable across table columns"
          error={xEqY ? 'X and Y variables must be different' : undefined}
        >
          <Select id="sens-x" value={sens.x_variable}
            onChange={handleXVarChange} options={VAR_OPTIONS} />
        </F>

        <F label="Y-Axis Variable" id="sens-y"
          tip={`The variable that changes across ROWS (top to bottom) in the 5×5 sensitivity table.\n\nChoose a variable that differs from the X-axis — must be a different input.`}
          helper="Variable across table rows"
          error={xEqY ? 'Must differ from X-axis' : undefined}
        >
          <Select id="sens-y" value={sens.y_variable}
            onChange={handleYVarChange} options={VAR_OPTIONS} />
        </F>

        <F label="Output Metric" id="sens-out"
          tip={`The metric calculated and displayed in each cell of the 5×5 table.\n\nLevered IRR is the most common choice. Use Profit Margin for a quick gut-check.`}
          helper="Value shown in each table cell"
        >
          <Select id="sens-out" value={sens.output_metric}
            onChange={(v) => updateConfig(`${base}.output_metric`, v as SensitivityMetric)}
            options={METRIC_OPTIONS}
          />
        </F>
      </div>

      {/* X range inputs */}
      <div>
        <div className="mb-2 flex items-center justify-between">
          <h4 className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#9CA3AF' }}>
            X-Axis Values — {SENSITIVITY_VARIABLE_LABELS[sens.x_variable]}
          </h4>
          <button
            className="text-xs hover:underline"
            style={{ color: '#1F4981' }}
            onClick={() => updateConfig(`${base}.x_range`, makeSensitivityRange(getBaseValueForVariable(sens.x_variable, config)))}
          >
            Reset to ±15%
          </button>
        </div>
        <p className="mb-3 text-xs" style={{ color: '#9CA3AF' }}>
          5 values to test — your base case should be in the middle (Value 3). Change any to test specific scenarios.
        </p>
        <div className="grid grid-cols-5 gap-2">
          {sens.x_range.map((val, idx) => (
            <div key={idx} className="flex flex-col gap-1">
              <label className="text-center text-xs font-semibold uppercase tracking-wide" style={{ color: idx === 2 ? '#1F4981' : '#374151' }}>
                {idx === 2 ? 'Base' : `Val ${idx + 1}`}
              </label>
              <NumberInput
                id={`sx-${idx}`}
                value={val}
                onChange={(v) => {
                  const newRange = [...sens.x_range];
                  newRange[idx] = v;
                  updateConfig(`${base}.x_range`, newRange);
                }}
                step={0.01}
              />
              <p className="text-center text-xs font-mono" style={{ color: '#9CA3AF' }}>
                {fmtSensVal(val, sens.x_variable)}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Y range inputs */}
      <div>
        <div className="mb-2 flex items-center justify-between">
          <h4 className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#9CA3AF' }}>
            Y-Axis Values — {SENSITIVITY_VARIABLE_LABELS[sens.y_variable]}
          </h4>
          <button
            className="text-xs hover:underline"
            style={{ color: '#1F4981' }}
            onClick={() => updateConfig(`${base}.y_range`, makeSensitivityRange(getBaseValueForVariable(sens.y_variable, config)))}
          >
            Reset to ±15%
          </button>
        </div>
        <p className="mb-3 text-xs" style={{ color: '#9CA3AF' }}>
          5 values to test — your base case should be in the middle (Value 3).
        </p>
        <div className="grid grid-cols-5 gap-2">
          {sens.y_range.map((val, idx) => (
            <div key={idx} className="flex flex-col gap-1">
              <label className="text-center text-xs font-semibold uppercase tracking-wide" style={{ color: idx === 2 ? '#1F4981' : '#374151' }}>
                {idx === 2 ? 'Base' : `Val ${idx + 1}`}
              </label>
              <NumberInput
                id={`sy-${idx}`}
                value={val}
                onChange={(v) => {
                  const newRange = [...sens.y_range];
                  newRange[idx] = v;
                  updateConfig(`${base}.y_range`, newRange);
                }}
                step={0.01}
              />
              <p className="text-center text-xs font-mono" style={{ color: '#9CA3AF' }}>
                {fmtSensVal(val, sens.y_variable)}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Preview matrix */}
      <div>
        <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide" style={{ color: '#9CA3AF' }}>
          Table Preview — {SENSITIVITY_METRIC_LABELS[sens.output_metric]}
        </h4>
        <div className="overflow-x-auto rounded-lg border" style={{ borderColor: '#E5E7EB' }}>
          <table className="w-full text-xs">
            <thead>
              <tr style={{ backgroundColor: '#1F4981' }}>
                <th className="px-2 py-1.5 text-left font-medium text-white" style={{ fontSize: '10px' }}>
                  Y \ X
                </th>
                {sens.x_range.map((x, i) => (
                  <th key={i} className="px-2 py-1.5 text-right font-medium text-white"
                    style={{ fontSize: '10px', backgroundColor: i === 2 ? '#152F54' : undefined }}>
                    {fmtSensVal(x, sens.x_variable)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sens.y_range.map((y, yi) => (
                <tr key={yi} style={{ backgroundColor: yi % 2 === 0 ? '#FFFFFF' : '#F8F9FA' }}>
                  <td className="px-2 py-1.5 font-medium"
                    style={{ color: '#1F4981', fontSize: '10px', backgroundColor: yi === 2 ? '#EEF2F9' : undefined }}>
                    {fmtSensVal(y, sens.y_variable)}
                  </td>
                  {sens.x_range.map((_, xi) => (
                    <td key={xi} className="px-2 py-1.5 text-right font-mono"
                      style={{ color: '#9CA3AF', fontSize: '10px', backgroundColor: yi === 2 && xi === 2 ? '#DBEAFE' : undefined }}>
                      —
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-1 text-xs" style={{ color: '#9CA3AF' }}>
          Actual values are computed by the Excel engine at download time. The center cell (base case) is highlighted in blue.
        </p>
      </div>

    </div>
  );
}
