/**
 * DollarInput — wraps NumberInput for dollar amounts.
 * Shows "$" prefix. Stores and emits full dollars.
 * Displays formatted with commas when idle; raw integer when editing.
 */
import { useState } from 'react';
import { cn } from '../../utils/cn';

export interface DollarInputProps {
  value:        number;  // full dollars
  onChange:     (value: number) => void;
  min?:         number;
  max?:         number;
  step?:        number;  // default 1000
  disabled?:    boolean;
  id?:          string;
  className?:   string;
  placeholder?: string;
}

function fmt(n: number): string {
  return Math.round(n).toLocaleString('en-US');
}

export function DollarInput({
  value, onChange,
  min = 0, max, step = 1000,
  disabled, id, className, placeholder,
}: DollarInputProps) {
  // null = display formatted prop; non-null = editing raw string
  const [localEdit, setLocalEdit] = useState<string | null>(null);

  const displayValue = localEdit !== null
    ? localEdit
    : (isFinite(value) ? fmt(value) : '');

  function handleFocus() {
    setLocalEdit(isFinite(value) ? String(Math.round(value)) : '');
  }

  function handleChange(e: React.ChangeEvent<HTMLInputElement>) {
    setLocalEdit(e.target.value);
  }

  function handleBlur() {
    const raw = (localEdit ?? '').replace(/,/g, '');
    setLocalEdit(null);
    const n = parseFloat(raw);
    if (isNaN(n)) return;
    let clamped = n;
    if (min !== undefined) clamped = Math.max(min, clamped);
    if (max !== undefined) clamped = Math.min(max, clamped);
    if (step) clamped = Math.round(clamped / step) * step;
    onChange(clamped);
  }

  return (
    <div className="relative flex items-center">
      <span
        className="pointer-events-none absolute left-3 select-none text-sm"
        style={{ color: '#6B7280' }}
      >
        $
      </span>
      <input
        id={id}
        type="text"
        inputMode="numeric"
        value={displayValue}
        placeholder={placeholder ?? '0'}
        disabled={disabled}
        className={cn(
          'h-9 w-full rounded-md border bg-white pl-7 pr-3 text-sm',
          'focus:outline-none focus:ring-2',
          disabled && 'cursor-not-allowed opacity-50',
          className,
        )}
        style={{ borderColor: '#E5E7EB', color: '#1A1A2E' }}
        onFocus={handleFocus}
        onChange={handleChange}
        onBlur={handleBlur}
      />
    </div>
  );
}
