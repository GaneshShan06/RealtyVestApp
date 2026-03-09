/**
 * DateInput — month picker (type="month").
 * Stores and emits "YYYY-MM-DD" (first of month) ISO strings.
 * Displays as "YYYY-MM" in the input (browser native month picker).
 */
import { cn } from '../../utils/cn';

export interface DateInputProps {
  value:      string;    // "YYYY-MM-DD"
  onChange:   (value: string) => void;  // emits "YYYY-MM-DD"
  min?:       string;    // "YYYY-MM-DD"
  max?:       string;    // "YYYY-MM-DD"
  disabled?:  boolean;
  id?:        string;
  className?: string;
}

/** "YYYY-MM-DD" → "YYYY-MM" for <input type="month"> */
function toMonthStr(iso: string): string {
  return iso.slice(0, 7);
}

/** "YYYY-MM" → "YYYY-MM-01" */
function fromMonthStr(month: string): string {
  return `${month}-01`;
}

export function DateInput({ value, onChange, min, max, disabled, id, className }: DateInputProps) {
  return (
    <input
      id={id}
      type="month"
      value={toMonthStr(value)}
      min={min ? toMonthStr(min) : undefined}
      max={max ? toMonthStr(max) : undefined}
      disabled={disabled}
      onChange={(e) => onChange(fromMonthStr(e.target.value))}
      className={cn(
        'h-9 w-full rounded-md border bg-white px-3 text-sm',
        'focus:outline-none focus:ring-2',
        disabled && 'cursor-not-allowed opacity-50',
        className,
      )}
      style={{ borderColor: '#E5E7EB', color: '#1A1A2E' }}
    />
  );
}
