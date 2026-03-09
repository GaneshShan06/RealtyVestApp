import { cn } from '../../utils/cn';

export interface SelectOption<T extends string = string> {
  value:       T;
  label:       string;
  description?: string;
}

export interface SelectProps<T extends string = string> {
  value:      T;
  onChange:   (value: T) => void;
  options:    SelectOption<T>[];
  disabled?:  boolean;
  id?:        string;
  className?: string;
}

export function Select<T extends string = string>({
  value, onChange, options, disabled, id, className,
}: SelectProps<T>) {
  return (
    <select
      id={id}
      value={value}
      disabled={disabled}
      onChange={(e) => onChange(e.target.value as T)}
      className={cn(
        'h-9 w-full rounded-md border bg-white px-3 text-sm appearance-none',
        'focus:outline-none focus:ring-2',
        disabled && 'cursor-not-allowed opacity-50',
        className,
      )}
      style={{ borderColor: '#E5E7EB', color: '#1A1A2E' }}
    >
      {options.map((opt) => (
        <option key={opt.value} value={opt.value}>
          {opt.label}
        </option>
      ))}
    </select>
  );
}
