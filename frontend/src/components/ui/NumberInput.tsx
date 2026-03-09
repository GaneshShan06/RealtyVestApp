import { useState } from 'react';
import { cn } from '../../utils/cn';

export interface NumberInputProps {
  value:        number;
  onChange:     (value: number) => void;
  min?:         number;
  max?:         number;
  step?:        number;
  placeholder?: string;
  disabled?:    boolean;
  className?:   string;
  id?:          string;
  prefix?:      React.ReactNode;
  suffix?:      React.ReactNode;
}

/**
 * Blur-commit numeric input.
 * localEdit is the string the user is currently typing (null = not editing).
 * External value changes propagate when the user is not focused.
 * onChange(parsedFloat) is called only on blur, after clamping to min/max.
 */
export function NumberInput({
  value, onChange, min, max, step,
  placeholder, disabled, className, id, prefix, suffix,
}: NumberInputProps) {
  // null = display prop value; non-null = user is actively editing
  const [localEdit, setLocalEdit] = useState<string | null>(null);

  const displayValue = localEdit !== null
    ? localEdit
    : (isFinite(value) ? String(value) : '');

  function handleFocus() {
    setLocalEdit(isFinite(value) ? String(value) : '');
  }

  function handleChange(e: React.ChangeEvent<HTMLInputElement>) {
    setLocalEdit(e.target.value);
  }

  function handleBlur() {
    const raw = localEdit ?? '';
    setLocalEdit(null);
    const n = parseFloat(raw);
    if (isNaN(n)) return;
    let clamped = n;
    if (min !== undefined) clamped = Math.max(min, clamped);
    if (max !== undefined) clamped = Math.min(max, clamped);
    if (step !== undefined && step > 0) clamped = Math.round(clamped / step) * step;
    onChange(clamped);
  }

  return (
    <div className="relative flex items-center">
      {prefix && (
        <span className="pointer-events-none absolute left-3 select-none text-sm" style={{ color: '#6B7280' }}>
          {prefix}
        </span>
      )}
      <input
        id={id}
        type="text"
        inputMode="decimal"
        value={displayValue}
        placeholder={placeholder}
        disabled={disabled}
        className={cn(
          'h-9 w-full rounded-md border bg-white text-sm',
          'focus:outline-none focus:ring-2',
          prefix ? 'pl-7' : 'pl-3',
          suffix ? 'pr-10' : 'pr-3',
          disabled && 'cursor-not-allowed opacity-50',
          className,
        )}
        style={{ borderColor: '#E5E7EB', color: '#1A1A2E' }}
        onFocus={handleFocus}
        onChange={handleChange}
        onBlur={handleBlur}
      />
      {suffix && (
        <span className="pointer-events-none absolute right-3 select-none text-sm" style={{ color: '#6B7280' }}>
          {suffix}
        </span>
      )}
    </div>
  );
}
