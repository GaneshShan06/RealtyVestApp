import { cn } from '../../utils/cn';

interface FormFieldProps {
  label:       string;
  helperText?: string;
  error?:      string;
  warning?:    string;
  required?:   boolean;
  id?:         string;
  children:    React.ReactNode;
  className?:  string;
}

export function FormField({
  label, helperText, error, warning, required,
  id, children, className,
}: FormFieldProps) {
  return (
    <div className={cn('flex flex-col gap-1', className)}>
      <label
        htmlFor={id}
        className="text-xs font-semibold uppercase tracking-wide"
        style={{ color: '#374151' }}
      >
        {label}
        {required && <span className="ml-1" style={{ color: '#DC2626' }}>*</span>}
      </label>

      {children}

      {error && (
        <p className="text-xs" style={{ color: '#DC2626' }}>{error}</p>
      )}
      {warning && !error && (
        <p className="text-xs" style={{ color: '#F59E0B' }}>⚠ {warning}</p>
      )}
      {helperText && !error && !warning && (
        <p className="text-xs" style={{ color: '#9CA3AF' }}>{helperText}</p>
      )}
    </div>
  );
}
