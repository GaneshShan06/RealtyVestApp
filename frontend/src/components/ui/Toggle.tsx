import { cn } from '../../utils/cn';

export interface ToggleProps {
  checked:    boolean;
  onChange:   (checked: boolean) => void;
  label?:     string;
  disabled?:  boolean;
  id?:        string;
  className?: string;
}

export function Toggle({ checked, onChange, label, disabled, id, className }: ToggleProps) {
  return (
    <label
      className={cn('flex cursor-pointer items-center gap-2', disabled && 'cursor-not-allowed opacity-50', className)}
      htmlFor={id}
    >
      <div className="relative">
        <input
          id={id}
          type="checkbox"
          className="sr-only"
          checked={checked}
          disabled={disabled}
          onChange={(e) => onChange(e.target.checked)}
        />
        {/* Track */}
        <div
          className={cn(
            'h-5 w-9 rounded-full transition-colors duration-200',
          )}
          style={{ backgroundColor: checked ? '#1F4981' : '#D1D5DB' }}
        />
        {/* Thumb */}
        <div
          className={cn(
            'absolute top-0.5 h-4 w-4 rounded-full bg-white shadow-sm transition-transform duration-200',
            checked ? 'translate-x-4' : 'translate-x-0.5',
          )}
        />
      </div>
      {label && <span className="text-sm font-medium" style={{ color: '#374151' }}>{label}</span>}
    </label>
  );
}
