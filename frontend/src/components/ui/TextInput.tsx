import { cn } from '../../utils/cn';

export interface TextInputProps {
  value:        string;
  onChange:     (value: string) => void;
  placeholder?: string;
  disabled?:    boolean;
  maxLength?:   number;
  className?:   string;
  id?:          string;
}

export function TextInput({
  value, onChange, placeholder, disabled, maxLength, className, id,
}: TextInputProps) {
  return (
    <input
      id={id}
      type="text"
      value={value}
      placeholder={placeholder}
      disabled={disabled}
      maxLength={maxLength}
      onChange={(e) => onChange(e.target.value)}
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
