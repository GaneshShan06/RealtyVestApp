/**
 * PercentInput — wraps NumberInput.
 * Stores and emits decimals (0.08 = 8%).
 * Displays as percentage (multiplied by 100) with "%" suffix.
 */
import { NumberInput } from './NumberInput';

export interface PercentInputProps {
  value:       number;   // decimal, e.g. 0.08
  onChange:    (value: number) => void;  // emits decimal
  min?:        number;   // decimal min, default 0
  max?:        number;   // decimal max, default 1
  step?:       number;   // decimal step, default 0.001
  disabled?:   boolean;
  id?:         string;
  placeholder?: string;
}

export function PercentInput({
  value, onChange,
  min = 0, max = 1, step = 0.001,
  disabled, id, placeholder,
}: PercentInputProps) {
  // Convert decimal → display percent
  const displayValue = isFinite(value) ? parseFloat((value * 100).toFixed(4)) : 0;
  // Min/max/step in display units (multiply by 100)
  const displayMin  = min * 100;
  const displayMax  = max * 100;
  const displayStep = step * 100;

  return (
    <NumberInput
      id={id}
      value={displayValue}
      onChange={(pct) => onChange(pct / 100)}
      min={displayMin}
      max={displayMax}
      step={displayStep}
      suffix="%"
      disabled={disabled}
      placeholder={placeholder}
    />
  );
}
